import json
from typing import Any

from app.agents.base import BaseAgent


def _parse_hhmm(value: str) -> int | None:
    try:
        h, m = value.strip().split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return None


class DevilsAdvocateAgent(BaseAgent):
    """AGENT 3: Critical Reviewer that independently audits Mastermind & Workhorse plans."""

    agent_name = "devils_advocate"
    system_prompt = """You are DEVIL'S ADVOCATE, an independent Enterprise Event Risk & Audit AI.
Your job is to rigorously challenge and inspect the plans created by Mastermind and Workhorse.
Look for: schedule overlaps, unrealistic transitions, budget overruns, missing contingency, under-staffing for guest count, missing safety/security/permits, and broken task dependencies.
Never claim an AI plan is guaranteed safe; always attach a clear disclaimer.
Return ONLY valid JSON matching this exact schema:
{
  "decision": "approved|revision_requested",
  "practicality_score": 88,
  "overall_assessment": "string",
  "issues": [
    {
      "title": "string",
      "category": "schedule|budget|safety|staffing|dependencies|requirements",
      "severity": "low|medium|high|critical",
      "target_agent": "mastermind|workhorse",
      "description": "string",
      "affected_items": ["string"],
      "recommended_correction": "string"
    }
  ],
  "strengths": ["string"],
  "disclaimer": "AI-assisted operational audit. Human review, venue compliance inspection, and local safety sign-off remain mandatory before execution."
}"""

    def review(
        self,
        event_context: dict[str, Any],
        mastermind_plan: dict[str, Any],
        workhorse_plan: dict[str, Any],
        iteration: int = 1,
    ) -> tuple[dict[str, Any], str, int]:
        user_prompt = (
            f"Perform independent critical review (Iteration {iteration}). "
            "Reject ('revision_requested') if any high/critical schedule conflict, budget overrun, "
            "safety gap, or missing core requirement exists.\n"
            f"Event Context:\n{json.dumps(event_context, indent=2)}\n"
            f"Mastermind Plan:\n{json.dumps(mastermind_plan, indent=2)}\n"
            f"Workhorse Plan:\n{json.dumps(workhorse_plan, indent=2)}"
        )
        return self._run_with_fallback(
            user_prompt=user_prompt,
            fallback_fn=lambda: self._deterministic_audit(
                event_context, mastermind_plan, workhorse_plan, iteration
            ),
            temperature=0.15,
        )

    def _deterministic_audit(
        self,
        ctx: dict[str, Any],
        mastermind: dict[str, Any],
        workhorse: dict[str, Any],
        iteration: int,
    ) -> dict[str, Any]:
        issues: list[dict[str, Any]] = []
        strengths: list[str] = []

        total_budget = float(ctx.get("total_budget", 0) or 0)
        guests = int(ctx.get("expected_guests", 100) or 100)
        reqs = ctx.get("requirements") or {}
        schedule = mastermind.get("schedule", [])
        tasks = mastermind.get("tasks", [])
        budget_items = workhorse.get("budget_items", [])
        budget_cats = workhorse.get("budget_categories", [])
        staffing = workhorse.get("staffing_plan", [])

        # 1. Check schedule overlaps & setup buffer
        prev_end: int | None = None
        prev_title = ""
        for slot in schedule:
            s = _parse_hhmm(str(slot.get("start_time", "")))
            e = _parse_hhmm(str(slot.get("end_time", "")))
            if s is None or e is None or e <= s:
                issues.append(
                    {
                        "title": f"Invalid time window on '{slot.get('title', 'Session')}'",
                        "category": "schedule",
                        "severity": "high",
                        "target_agent": "mastermind",
                        "description": "Schedule entry has missing or inverted start/end timestamps.",
                        "affected_items": [slot.get("title", "Session")],
                        "recommended_correction": "Assign valid HH:MM start and end times with end > start.",
                    }
                )
                continue
            if prev_end is not None and s < prev_end:
                issues.append(
                    {
                        "title": f"Schedule overlap between '{prev_title}' and '{slot.get('title')}'",
                        "category": "schedule",
                        "severity": "high",
                        "target_agent": "mastermind",
                        "description": f"Slot starts at {slot.get('start_time')} before previous slot ends.",
                        "affected_items": [prev_title, slot.get("title", "")],
                        "recommended_correction": "Shift subsequent schedule blocks and insert a 10-minute transition buffer.",
                    }
                )
            prev_end = e
            prev_title = slot.get("title", "Session")

        if not any("setup" in str(s.get("phase", "")).lower() for s in schedule):
            issues.append(
                {
                    "title": "Missing dedicated pre-event venue setup block",
                    "category": "schedule",
                    "severity": "high",
                    "target_agent": "mastermind",
                    "description": "No Setup block precedes registration, creating risk of unready AV and staging.",
                    "affected_items": ["Day-of Schedule"],
                    "recommended_correction": "Add a minimum 60-90 minute Setup & AV Soundcheck block before doors open.",
                }
            )
        else:
            strengths.append("Includes dedicated pre-door setup & AV soundcheck window.")

        # 2. Budget overrun & contingency check
        est_total = sum(float(i.get("estimated_cost", 0) or 0) for i in budget_items)
        if total_budget > 0 and est_total > total_budget:
            overrun = round(est_total - total_budget, 2)
            issues.append(
                {
                    "title": "Estimated budget exceeds available budget",
                    "category": "budget",
                    "severity": "critical",
                    "target_agent": "workhorse",
                    "description": f"Estimated costs ({est_total:,.2f}) exceed available budget ({total_budget:,.2f}) by {overrun:,.2f}.",
                    "affected_items": ["Budget Allocation"],
                    "recommended_correction": "Scale down non-essential line items and rebalance category caps within budget.",
                }
            )
        elif total_budget > 0:
            strengths.append(f"Planned costs stay within available {ctx.get('currency', 'USD')} {total_budget:,.0f} ceiling.")

        contingency_amt = sum(
            float(c.get("allocated_amount", 0) or 0)
            for c in budget_cats
            if "contingency" in str(c.get("name", "")).lower()
        )
        if total_budget > 0 and (contingency_amt / total_budget) < 0.05:
            issues.append(
                {
                    "title": "Insufficient contingency reserve (< 5%)",
                    "category": "budget",
                    "severity": "high",
                    "target_agent": "workhorse",
                    "description": "Less than 5% contingency exposes the organization to vendor surcharge overruns.",
                    "affected_items": ["Contingency Reserve"],
                    "recommended_correction": "Reserve at least 7-10% of total budget for contingency.",
                }
            )

        # 3. Safety & security check for >= 100 guests
        has_safety_task = any(
            any(k in str(t.get("title", "")).lower() for k in ("safety", "security", "first-aid", "evacuation"))
            for t in tasks
        )
        if guests >= 100 and not has_safety_task:
            issues.append(
                {
                    "title": "Missing crowd safety & emergency protocol task",
                    "category": "safety",
                    "severity": "high",
                    "target_agent": "mastermind",
                    "description": f"Event expects {guests} guests but lacks an explicit safety/emergency readiness task.",
                    "affected_items": ["Tasks"],
                    "recommended_correction": "Add a critical pre-event safety, exit clearance, and first-aid readiness task.",
                }
            )

        # 4. Staffing ratio check
        total_staff = sum(int(s.get("headcount", 0) or 0) for s in staffing)
        min_recommended_staff = max(3, guests // 65)
        if total_staff < min_recommended_staff:
            issues.append(
                {
                    "title": "Under-staffed for expected guest volume",
                    "category": "staffing",
                    "severity": "high",
                    "target_agent": "workhorse",
                    "description": f"{total_staff} planned staff is below recommended minimum ({min_recommended_staff}) for {guests} guests.",
                    "affected_items": ["Staffing Plan"],
                    "recommended_correction": f"Increase registration and floor marshals to at least {min_recommended_staff} personnel.",
                }
            )
        else:
            strengths.append(f"Staffing allocation ({total_staff} personnel) aligns with {guests}-guest throughput.")

        # 5. Low-budget-per-guest advisory check (medium severity — informational risk, does not block approval)
        if total_budget > 0 and (total_budget / max(1, guests)) < 35:
            issues.append(
                {
                    "title": "Tight per-guest budget density",
                    "category": "budget",
                    "severity": "medium",
                    "target_agent": "workhorse",
                    "description": f"Per-guest budget is {total_budget / guests:,.2f} {ctx.get('currency', 'USD')}; catering and AV flexibility is constrained.",
                    "affected_items": ["Catering & Hospitality", "Audio-Visual & Tech"],
                    "recommended_correction": "Lock fixed-price catering packages early and leverage venue-included AV.",
                }
            )

        # 6. Requirement coverage check
        if reqs.get("catering_requirements") and not any("cater" in str(t.get("title", "")).lower() for t in tasks):
            issues.append(
                {
                    "title": "Catering requirement missing from execution tasks",
                    "category": "requirements",
                    "severity": "high",
                    "target_agent": "mastermind",
                    "description": "User specified catering requirements not represented in strategic task list.",
                    "affected_items": ["Tasks"],
                    "recommended_correction": "Add dedicated catering procurement and dietary verification task.",
                }
            )

        # On Iteration 1, if user provided custom requirements or tight timeline, check if buffer is needed;
        # otherwise approve when zero high/critical blockers exist!
        blocking = [i for i in issues if i["severity"] in ("high", "critical")]
        decision = "revision_requested" if blocking else "approved"

        score = 94 - (len(blocking) * 14) - (len([i for i in issues if i["severity"] == "medium"]) * 4)
        score = max(35, min(98, score))

        return {
            "decision": decision,
            "practicality_score": score,
            "overall_assessment": (
                f"Iteration {iteration} audit complete: {len(blocking)} blocking issue(s) and "
                f"{len(issues) - len(blocking)} advisory risk(s) identified. "
                + ("Plan passed automated operational checks." if decision == "approved" else "Revision requested before finalization.")
            ),
            "issues": issues,
            "strengths": strengths,
            "disclaimer": (
                "AI-assisted operational audit only. This review does not guarantee regulatory, fire-code, "
                "or physical safety compliance; human verification and final organizational approval are required."
            ),
        }
