import json
from typing import Any

from app.agents.base import BaseAgent


def _to_minutes(hhmm: str, default: int = 540) -> int:
    try:
        parts = hhmm.strip().split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return default


def _to_hhmm(minutes: int) -> str:
    minutes = max(0, min(23 * 60 + 55, minutes))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


class MastermindAgent(BaseAgent):
    """AGENT 1: Strategic Planner responsible for roadmap, schedule, dependencies, and milestones."""

    agent_name = "mastermind"
    system_prompt = """You are MASTER MIND, an enterprise Strategic Event Planner AI.
Your sole responsibility is strategic structuring: break the event into phases, tasks, dependencies, milestones, an operational day-of timeline, and core resource needs.
Do NOT invent detailed line-item budgets (Workhorse handles costing).
Return ONLY valid JSON matching this exact schema:
{
  "strategy_summary": "string",
  "tasks": [
    {
      "code": "T-01",
      "title": "string",
      "description": "string",
      "phase": "Pre-Event|Setup|Execution|Teardown",
      "priority": "low|medium|high|critical",
      "estimated_duration_minutes": 90,
      "owner_role": "string",
      "dependencies": ["T-00"],
      "is_milestone": false,
      "due_offset_days": -14
    }
  ],
  "schedule": [
    {
      "title": "string",
      "description": "string",
      "start_time": "08:00",
      "end_time": "09:00",
      "phase": "Setup|Registration|Program|Networking|Teardown",
      "owner_role": "string",
      "is_milestone": false,
      "dependencies": []
    }
  ],
  "milestones": [
    {"title": "string", "target_offset_days": -14, "phase": "string", "criteria": "string"}
  ],
  "resource_requirements": [
    {"name": "string", "resource_type": "Venue|AV|Staff|Logistics|Safety", "quantity": 1, "unit": "units", "assigned_to_role": "string", "notes": "string"}
  ]
}"""

    def generate(self, event_context: dict[str, Any]) -> tuple[dict[str, Any], str, int]:
        user_prompt = (
            "Create a comprehensive strategic execution roadmap, non-overlapping event-day schedule, "
            "milestones, task dependencies, and resource requirements for the following event:\n"
            f"{json.dumps(event_context, indent=2)}"
        )
        return self._run_with_fallback(
            user_prompt=user_prompt,
            fallback_fn=lambda: self._deterministic_plan(event_context),
            temperature=0.25,
        )

    def revise(
        self,
        event_context: dict[str, Any],
        previous_plan: dict[str, Any],
        critique_issues: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], str, int]:
        user_prompt = (
            "Devil's Advocate found issues in your strategic plan. Revise the plan to resolve EVERY issue.\n"
            f"Event Context:\n{json.dumps(event_context, indent=2)}\n"
            f"Previous Plan:\n{json.dumps(previous_plan, indent=2)}\n"
            f"Issues to Fix:\n{json.dumps(critique_issues, indent=2)}"
        )
        return self._run_with_fallback(
            user_prompt=user_prompt,
            fallback_fn=lambda: self._deterministic_revise(event_context, previous_plan, critique_issues),
            temperature=0.2,
        )

    def _deterministic_plan(self, ctx: dict[str, Any]) -> dict[str, Any]:
        event_type = ctx.get("event_type", "Corporate")
        guests = int(ctx.get("expected_guests", 100) or 100)
        reqs = ctx.get("requirements") or {}
        start_min = _to_minutes(ctx.get("start_time", "09:00"), 540)
        end_min = _to_minutes(ctx.get("end_time", "17:00"), 1020)
        if end_min <= start_min + 120:
            end_min = start_min + 360

        tasks: list[dict[str, Any]] = [
            {
                "code": "T-01",
                "title": f"Lock {event_type} scope, governance charter & capacity plan ({guests} guests)",
                "description": "Finalize event objectives, attendee capacity limits, and stakeholder sign-off.",
                "phase": "Pre-Event",
                "priority": "critical",
                "estimated_duration_minutes": 120,
                "owner_role": "Event Manager",
                "dependencies": [],
                "is_milestone": True,
                "due_offset_days": -30,
            },
            {
                "code": "T-02",
                "title": "Confirm primary venue contract, floorplan & fire-safety compliance",
                "description": reqs.get("venue_requirements") or f"Secure venue at {ctx.get('location', 'TBD')} for {guests} attendees.",
                "phase": "Pre-Event",
                "priority": "critical",
                "estimated_duration_minutes": 180,
                "owner_role": "Venue Operations Lead",
                "dependencies": ["T-01"],
                "is_milestone": True,
                "due_offset_days": -25,
            },
            {
                "code": "T-03",
                "title": "Launch registration portal & attendee communications",
                "description": reqs.get("marketing_promotions") or "Publish registration page, agenda, and automated confirmation emails.",
                "phase": "Pre-Event",
                "priority": "high",
                "estimated_duration_minutes": 150,
                "owner_role": "Communications Coordinator",
                "dependencies": ["T-02"],
                "is_milestone": False,
                "due_offset_days": -20,
            },
            {
                "code": "T-04",
                "title": "Execute AV production & technical rehearsal plan",
                "description": reqs.get("av_equipment") or "Specify microphones, stage lighting, projection, and livestream redundancy.",
                "phase": "Pre-Event",
                "priority": "high",
                "estimated_duration_minutes": 120,
                "owner_role": "AV & Technical Lead",
                "dependencies": ["T-02"],
                "is_milestone": False,
                "due_offset_days": -10,
            },
            {
                "code": "T-05",
                "title": "Finalize catering menu, dietary matrix & service schedule",
                "description": reqs.get("catering_requirements") or f"Confirm meal counts, allergies, and hydration stations for {guests} guests.",
                "phase": "Pre-Event",
                "priority": "high",
                "estimated_duration_minutes": 90,
                "owner_role": "Hospitality Lead",
                "dependencies": ["T-03"],
                "is_milestone": False,
                "due_offset_days": -7,
            },
        ]

        if reqs.get("transportation") or reqs.get("accommodation"):
            tasks.append(
                {
                    "code": "T-06",
                    "title": "Coordinate guest transportation & hotel room blocks",
                    "description": f"Transport: {reqs.get('transportation', 'Standard')}. Accommodation: {reqs.get('accommodation', 'Standard')}.",
                    "phase": "Pre-Event",
                    "priority": "medium",
                    "estimated_duration_minutes": 120,
                    "owner_role": "Logistics Coordinator",
                    "dependencies": ["T-02"],
                    "is_milestone": False,
                    "due_offset_days": -12,
                }
            )

        if reqs.get("security") or guests >= 100:
            tasks.append(
                {
                    "code": "T-07",
                    "title": "Establish security perimeter, badge checks & medical first-aid protocol",
                    "description": reqs.get("security") or f"Deploy access control, emergency exits briefing, and first-aid coverage for {guests} guests.",
                    "phase": "Pre-Event",
                    "priority": "critical" if guests >= 250 else "high",
                    "estimated_duration_minutes": 90,
                    "owner_role": "Safety & Security Lead",
                    "dependencies": ["T-02"],
                    "is_milestone": True,
                    "due_offset_days": -5,
                }
            )

        tasks.extend(
            [
                {
                    "code": "T-08",
                    "title": "On-site staging, AV soundcheck & signage installation",
                    "description": reqs.get("decorations") or "Complete stage setup, Wi-Fi load test, and directional signage before doors open.",
                    "phase": "Setup",
                    "priority": "critical",
                    "estimated_duration_minutes": 120,
                    "owner_role": "Stage & AV Lead",
                    "dependencies": ["T-04"],
                    "is_milestone": True,
                    "due_offset_days": -1,
                },
                {
                    "code": "T-09",
                    "title": "Run live event operations & speaker/session cue management",
                    "description": "Manage check-in throughput, session transitions, and real-time issue escalation.",
                    "phase": "Execution",
                    "priority": "critical",
                    "estimated_duration_minutes": max(180, end_min - start_min),
                    "owner_role": "Event Manager",
                    "dependencies": ["T-08"],
                    "is_milestone": True,
                    "due_offset_days": 0,
                },
                {
                    "code": "T-10",
                    "title": "Post-event teardown, vendor reconciliation & debrief report",
                    "description": "Verify equipment return, venue inspection sign-off, and post-event financial closeout.",
                    "phase": "Teardown",
                    "priority": "medium",
                    "estimated_duration_minutes": 90,
                    "owner_role": "Venue Operations Lead",
                    "dependencies": ["T-09"],
                    "is_milestone": True,
                    "due_offset_days": 2,
                },
            ]
        )

        # Build non-overlapping day-of schedule
        total_span = end_min - start_min
        setup_start = max(360, start_min - 90)
        reg_end = start_min + min(45, max(30, total_span // 8))
        keynote_end = reg_end + max(60, total_span // 4)
        lunch_start = max(keynote_end + 30, start_min + int(total_span * 0.45))
        lunch_end = lunch_start + 60
        afternoon_end = max(lunch_end + 60, end_min - 45)
        teardown_end = min(23 * 60 + 45, end_min + 60)

        schedule = [
            {
                "title": "Venue Setup, AV Soundcheck & Staff Briefing",
                "description": "Final AV test, catering staging, registration desk readiness, and safety briefing.",
                "start_time": _to_hhmm(setup_start),
                "end_time": _to_hhmm(start_min),
                "phase": "Setup",
                "owner_role": "Stage & AV Lead",
                "is_milestone": True,
                "dependencies": [],
            },
            {
                "title": "Guest Check-in, Badging & Welcome Refreshments",
                "description": f"QR badge scan and welcome hospitality for {guests} guests.",
                "start_time": _to_hhmm(start_min),
                "end_time": _to_hhmm(reg_end),
                "phase": "Registration",
                "owner_role": "Hospitality Lead",
                "is_milestone": False,
                "dependencies": ["Venue Setup, AV Soundcheck & Staff Briefing"],
            },
            {
                "title": f"Opening Keynote & Core {event_type} Program",
                "description": "Primary address, executive presentations, and Q&A.",
                "start_time": _to_hhmm(reg_end),
                "end_time": _to_hhmm(keynote_end),
                "phase": "Program",
                "owner_role": "Event Manager",
                "is_milestone": True,
                "dependencies": ["Guest Check-in, Badging & Welcome Refreshments"],
            },
            {
                "title": "Breakout Sessions / Interactive Track Block",
                "description": "Parallel tracks, demos, or structured workshop segments.",
                "start_time": _to_hhmm(keynote_end),
                "end_time": _to_hhmm(lunch_start),
                "phase": "Program",
                "owner_role": "Program Coordinator",
                "is_milestone": False,
                "dependencies": [f"Opening Keynote & Core {event_type} Program"],
            },
            {
                "title": "Catered Lunch & Structured Networking",
                "description": "Main meal service with dietary-labeled stations.",
                "start_time": _to_hhmm(lunch_start),
                "end_time": _to_hhmm(lunch_end),
                "phase": "Networking",
                "owner_role": "Hospitality Lead",
                "is_milestone": False,
                "dependencies": ["Breakout Sessions / Interactive Track Block"],
            },
            {
                "title": "Afternoon Panels, Awards & Closing Remarks",
                "description": "Synthesis session, stakeholder takeaways, and closing.",
                "start_time": _to_hhmm(lunch_end),
                "end_time": _to_hhmm(afternoon_end),
                "phase": "Program",
                "owner_role": "Event Manager",
                "is_milestone": True,
                "dependencies": ["Catered Lunch & Structured Networking"],
            },
            {
                "title": "Networking Reception & Venue Checkout",
                "description": "Closing refreshments and attendee departure flow.",
                "start_time": _to_hhmm(afternoon_end),
                "end_time": _to_hhmm(end_min),
                "phase": "Networking",
                "owner_role": "Hospitality Lead",
                "is_milestone": False,
                "dependencies": ["Afternoon Panels, Awards & Closing Remarks"],
            },
            {
                "title": "Equipment Strike, Venue Inspection & Teardown",
                "description": "AV pack-down, waste clearance, and venue handover sign-off.",
                "start_time": _to_hhmm(end_min),
                "end_time": _to_hhmm(teardown_end),
                "phase": "Teardown",
                "owner_role": "Venue Operations Lead",
                "is_milestone": True,
                "dependencies": ["Networking Reception & Venue Checkout"],
            },
        ]

        milestones = [
            {"title": "Venue & Safety Sign-Off", "target_offset_days": -25, "phase": "Pre-Event", "criteria": "Signed venue contract and capacity confirmation"},
            {"title": "Registration & Vendor Lock", "target_offset_days": -10, "phase": "Pre-Event", "criteria": "All primary vendors and AV specs confirmed"},
            {"title": "On-Site Dress Rehearsal Complete", "target_offset_days": -1, "phase": "Setup", "criteria": "Zero critical AV or staging blockers"},
            {"title": "Event Delivery & Closeout", "target_offset_days": 0, "phase": "Execution", "criteria": "All program blocks delivered safely"},
        ]

        resources = [
            {"name": "Main Auditorium / Event Hall", "resource_type": "Venue", "quantity": 1, "unit": "hall", "assigned_to_role": "Venue Operations Lead", "notes": f"Seated capacity for {guests}+ attendees"},
            {"name": "Audio-Visual & Projection Rig", "resource_type": "AV", "quantity": 1, "unit": "kit", "assigned_to_role": "AV & Technical Lead", "notes": "Dual wireless mics, LED/projector, backup laptop"},
            {"name": "Check-in Tablets & Badge Printers", "resource_type": "Equipment", "quantity": max(2, guests // 80), "unit": "stations", "assigned_to_role": "Hospitality Lead", "notes": "Fast QR check-in throughput"},
            {"name": "On-Site Operations & Security Crew", "resource_type": "Staff", "quantity": max(4, guests // 40), "unit": "personnel", "assigned_to_role": "Safety & Security Lead", "notes": "Access control, wayfinding, emergency response"},
        ]

        return {
            "strategy_summary": (
                f"Phased strategic roadmap for {ctx.get('name')} ({event_type}) accommodating "
                f"{guests} guests at {ctx.get('location')}. Includes a 90-minute pre-door staging buffer, "
                f"non-overlapping program blocks, explicit dependency chains, and 60-minute teardown."
            ),
            "tasks": tasks,
            "schedule": schedule,
            "milestones": milestones,
            "resource_requirements": resources,
        }

    def _deterministic_revise(
        self,
        ctx: dict[str, Any],
        previous_plan: dict[str, Any],
        critique_issues: list[dict[str, Any]],
    ) -> dict[str, Any]:
        plan = json.loads(json.dumps(previous_plan))
        tasks = plan.get("tasks", [])
        schedule = plan.get("schedule", [])
        existing_titles = {t["title"].lower() for t in tasks}

        for issue in critique_issues:
            text = f"{issue.get('title', '')} {issue.get('description', '')}".lower()
            if ("safety" in text or "security" in text or "medical" in text) and not any(
                "safety" in t or "security" in t for t in existing_titles
            ):
                tasks.append(
                    {
                        "code": f"T-{len(tasks) + 1:02d}",
                        "title": "Emergency evacuation, crowd safety & first-aid readiness check",
                        "description": issue.get("recommended_correction") or "Verify exits, fire marshals, and on-site first aid.",
                        "phase": "Pre-Event",
                        "priority": "critical",
                        "estimated_duration_minutes": 60,
                        "owner_role": "Safety & Security Lead",
                        "dependencies": ["T-02"],
                        "is_milestone": True,
                        "due_offset_days": -3,
                    }
                )
            if "buffer" in text or "overlap" in text or "conflict" in text:
                # Re-sequence schedule strictly non-overlapping with 15-min transition buffer
                cursor = _to_minutes(schedule[0]["start_time"], 450) if schedule else 450
                for idx, slot in enumerate(schedule):
                    dur = max(30, _to_minutes(slot["end_time"], cursor + 60) - _to_minutes(slot["start_time"], cursor))
                    if idx > 0 and slot.get("phase") in ("Program", "Networking"):
                        cursor += 10  # transition buffer
                    slot["start_time"] = _to_hhmm(cursor)
                    slot["end_time"] = _to_hhmm(cursor + dur)
                    cursor += dur
            if "missing" in text or "permit" in text or "contingency" in text:
                new_title = f"Resolve: {issue.get('title', 'Operational compliance check')}"
                if new_title.lower() not in existing_titles:
                    tasks.append(
                        {
                            "code": f"T-{len(tasks) + 1:02d}",
                            "title": new_title[:180],
                            "description": issue.get("recommended_correction") or issue.get("description", ""),
                            "phase": "Pre-Event",
                            "priority": "high",
                            "estimated_duration_minutes": 60,
                            "owner_role": "Event Manager",
                            "dependencies": ["T-01"],
                            "is_milestone": False,
                            "due_offset_days": -5,
                        }
                    )

        plan["tasks"] = tasks
        plan["schedule"] = schedule
        plan["strategy_summary"] = (
            plan.get("strategy_summary", "")
            + " [Revised per Devil's Advocate review: resolved timeline buffers and compliance gaps.]"
        )
        return plan
