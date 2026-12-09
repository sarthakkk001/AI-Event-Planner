import time
from datetime import timedelta
from typing import Any

from flask import current_app

from app.agents import DevilsAdvocateAgent, MastermindAgent, WorkhorseAgent
from app.extensions import db
from app.models import (
    AIAgentReview,
    AIAgentRun,
    AuditLog,
    BudgetCategory,
    BudgetItem,
    Event,
    Notification,
    OrganizationMember,
    Resource,
    RiskAssessment,
    Schedule,
    Task,
    Vendor,
)
from app.models.base import utcnow
from app.services.llm_client import ConfigurableLLMClient

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _build_event_context(event: Event) -> dict[str, Any]:
    reqs = event.requirements.to_dict() if event.requirements else {}
    return {
        "event_id": event.id,
        "name": event.name,
        "category": event.category,
        "event_type": event.event_type,
        "description": event.description or "",
        "event_date": event.event_date.isoformat() if event.event_date else None,
        "start_time": event.start_time,
        "end_time": event.end_time,
        "location": event.location,
        "expected_guests": event.expected_guests,
        "total_budget": float(event.total_budget or 0),
        "currency": event.currency,
        "budget_flexibility": event.budget_flexibility,
        "priority_mode": event.priority_mode,
        "requirements": reqs,
    }


def _compute_due_date(event: Event, offset_days: Any):
    if not event.event_date:
        return None
    try:
        offset = int(offset_days)
    except Exception:
        offset = -7
    return event.event_date + timedelta(days=offset)


def _persist_plan_entities(
    event: Event,
    run: AIAgentRun,
    mastermind_out: dict[str, Any],
    workhorse_out: dict[str, Any],
    da_out: dict[str, Any],
    triggered_by: int | None,
) -> str:
    """Persist schedules, tasks, budgets, resources, vendors, and risks into PostgreSQL."""
    # Clear prior plan artifacts for clean regeneration (actual_expenses keep SET NULL category_id)
    Schedule.query.filter_by(event_id=event.id).delete()
    Task.query.filter_by(event_id=event.id).delete()
    BudgetItem.query.filter_by(event_id=event.id).delete()
    BudgetCategory.query.filter_by(event_id=event.id).delete()
    Resource.query.filter_by(event_id=event.id).delete()
    Vendor.query.filter_by(event_id=event.id).delete()
    RiskAssessment.query.filter_by(event_id=event.id).delete()
    db.session.flush()

    # 1. Schedules
    for idx, slot in enumerate(mastermind_out.get("schedule", [])):
        db.session.add(
            Schedule(
                event_id=event.id,
                title=str(slot.get("title", f"Block {idx + 1}"))[:200],
                description=slot.get("description", ""),
                start_time=str(slot.get("start_time", "09:00"))[:32],
                end_time=str(slot.get("end_time", "10:00"))[:32],
                phase=str(slot.get("phase", "Program"))[:80],
                owner_role=str(slot.get("owner_role", "Event Manager"))[:100],
                is_milestone=bool(slot.get("is_milestone", False)),
                dependencies=slot.get("dependencies") or [],
                conflict_flag=False,
                sort_order=idx,
            )
        )

    # 2. Tasks (Strategic tasks from Mastermind + Operational checklist items from Workhorse)
    for t in mastermind_out.get("tasks", []):
        prio = str(t.get("priority", "medium")).lower()
        if prio not in Task.VALID_PRIORITIES:
            prio = "medium"
        db.session.add(
            Task(
                event_id=event.id,
                created_by=triggered_by,
                title=str(t.get("title", "Strategic Task"))[:220],
                description=t.get("description", ""),
                status="pending",
                priority=prio,
                due_date=_compute_due_date(event, t.get("due_offset_days", -7)),
                estimated_duration_minutes=int(t.get("estimated_duration_minutes", 60) or 60),
                owner_role=str(t.get("owner_role", "Event Manager"))[:100],
                dependencies=t.get("dependencies") or [],
                is_milestone=bool(t.get("is_milestone", False)),
            )
        )

    for c in workhorse_out.get("operational_checklist", []):
        prio = str(c.get("priority", "medium")).lower()
        if prio not in Task.VALID_PRIORITIES:
            prio = "medium"
        db.session.add(
            Task(
                event_id=event.id,
                created_by=triggered_by,
                title=str(c.get("title", "Operational Task"))[:220],
                description=c.get("description", ""),
                status="pending",
                priority=prio,
                due_date=_compute_due_date(event, c.get("due_offset_days", -5)),
                estimated_duration_minutes=int(c.get("estimated_duration_minutes", 45) or 45),
                owner_role=str(c.get("owner_role", "Operations Lead"))[:100],
                dependencies=[],
                is_milestone=False,
            )
        )

    # 3. Budget Categories & Items
    category_lookup: dict[str, BudgetCategory] = {}
    for cat in workhorse_out.get("budget_categories", []):
        cat_name = str(cat.get("name", "General"))[:100]
        bc = BudgetCategory(
            event_id=event.id,
            name=cat_name,
            allocated_amount=round(float(cat.get("allocated_amount", 0) or 0), 2),
            description=cat.get("description", ""),
            color=str(cat.get("color", "#3B82F6"))[:20],
        )
        db.session.add(bc)
        category_lookup[cat_name.lower()] = bc
    db.session.flush()

    default_cat = next(iter(category_lookup.values()), None)
    if default_cat is None:
        default_cat = BudgetCategory(
            event_id=event.id,
            name="General Operations",
            allocated_amount=float(event.total_budget or 0),
            color="#3B82F6",
        )
        db.session.add(default_cat)
        db.session.flush()
        category_lookup["general operations"] = default_cat

    for item in workhorse_out.get("budget_items", []):
        cat_key = str(item.get("category_name", "")).lower()
        cat_obj = category_lookup.get(cat_key, default_cat)
        qty = float(item.get("quantity", 1) or 1)
        est = round(float(item.get("estimated_cost", 0) or 0), 2)
        unit = round(float(item.get("unit_cost", est / max(1.0, qty)) or 0), 2)
        db.session.add(
            BudgetItem(
                event_id=event.id,
                category_id=cat_obj.id,
                name=str(item.get("name", "Line Item"))[:180],
                description=item.get("description", ""),
                quantity=qty,
                unit_cost=unit,
                estimated_cost=est,
                cost_optimization_note=item.get("cost_optimization_note"),
                alternative_suggestion=item.get("alternative_suggestion"),
                status="planned",
            )
        )

    # 4. Resources & Vendors
    for res in workhorse_out.get("resource_plan", []):
        db.session.add(
            Resource(
                event_id=event.id,
                name=str(res.get("name", "Resource"))[:180],
                resource_type=str(res.get("resource_type", "Equipment"))[:64],
                quantity=float(res.get("quantity", 1) or 1),
                unit=str(res.get("unit", "units"))[:32],
                status="needed",
                assigned_to_role=str(res.get("assigned_to_role", "Operations"))[:100],
                notes=res.get("notes"),
            )
        )

    for ven in workhorse_out.get("vendor_requirements", []):
        db.session.add(
            Vendor(
                event_id=event.id,
                name=str(ven.get("name", "Vendor"))[:180],
                category=str(ven.get("category", "Services"))[:80],
                requirement_summary=ven.get("requirement_summary"),
                estimated_cost=round(float(ven.get("estimated_cost", 0) or 0), 2),
                status="identified",
                notes=ven.get("notes"),
            )
        )

    # 5. Risk Assessments from Devil's Advocate
    highest_rank = 1
    for issue in da_out.get("issues", []):
        sev = str(issue.get("severity", "medium")).lower()
        if sev not in RiskAssessment.VALID_SEVERITIES:
            sev = "medium"
        highest_rank = max(highest_rank, SEVERITY_RANK.get(sev, 1))
        db.session.add(
            RiskAssessment(
                event_id=event.id,
                ai_run_id=run.id,
                iteration_number=run.iterations_used,
                title=str(issue.get("title", "Identified Risk"))[:220],
                category=str(issue.get("category", "operational"))[:64],
                severity=sev,
                description=issue.get("description", ""),
                affected_items=issue.get("affected_items") or [],
                recommended_correction=issue.get("recommended_correction"),
                status="open",
            )
        )

    rank_to_level = {1: "low", 2: "medium", 3: "high", 4: "critical"}
    return rank_to_level[highest_rank]


class TrioCoordinator:
    """Central orchestration service coordinating Mastermind, Workhorse, and Devil's Advocate."""

    def __init__(self, llm_client: ConfigurableLLMClient | None = None):
        self.llm = llm_client or ConfigurableLLMClient()
        self.mastermind = MastermindAgent(self.llm)
        self.workhorse = WorkhorseAgent(self.llm)
        self.devils_advocate = DevilsAdvocateAgent(self.llm)

    def execute_for_event(
        self,
        event: Event,
        triggered_by: int | None = None,
        max_iterations: int | None = None,
    ) -> AIAgentRun:
        cfg_iters = int(current_app.config.get("AI_MAX_REVIEW_ITERATIONS", 3)) if current_app else 3
        max_iters = max(1, min(5, int(max_iterations or cfg_iters)))
        model_name = self.llm.model if self.llm.is_configured else "deterministic-engine-v1"

        run = AIAgentRun(
            event_id=event.id,
            triggered_by=triggered_by,
            status="running",
            provider_mode="llm" if self.llm.is_configured else "deterministic_fallback",
            model_name=model_name,
            max_iterations=max_iters,
            iterations_used=0,
            final_verdict="pending",
            started_at=utcnow(),
        )
        event.status = "ai_planning"
        db.session.add(run)
        db.session.commit()

        started_wall = time.perf_counter()
        ctx = _build_event_context(event)

        try:
            modes_used = set()

            # Step 1: Mastermind initial strategic plan
            mm_out, mm_mode, mm_ms = self.mastermind.generate(ctx)
            modes_used.add(mm_mode)
            db.session.add(
                AIAgentReview(
                    ai_run_id=run.id,
                    event_id=event.id,
                    iteration_number=1,
                    agent_name="mastermind",
                    status="completed",
                    decision="generated",
                    payload=mm_out,
                    summary=mm_out.get("strategy_summary", "Strategic roadmap generated."),
                    duration_ms=mm_ms,
                )
            )

            # Step 2: Workhorse initial execution & budget plan
            wh_out, wh_mode, wh_ms = self.workhorse.generate(ctx, mm_out)
            modes_used.add(wh_mode)
            db.session.add(
                AIAgentReview(
                    ai_run_id=run.id,
                    event_id=event.id,
                    iteration_number=1,
                    agent_name="workhorse",
                    status="completed",
                    decision="generated",
                    payload=wh_out,
                    summary=(
                        f"Allocated {wh_out.get('budget_summary', {}).get('total_estimated', 0)} "
                        f"{event.currency} across {len(wh_out.get('budget_categories', []))} categories."
                    ),
                    duration_ms=wh_ms,
                )
            )

            # Step 3..N: Devil's Advocate critical review & correction loop
            da_out: dict[str, Any] = {}
            iteration = 1
            while True:
                da_out, da_mode, da_ms = self.devils_advocate.review(ctx, mm_out, wh_out, iteration=iteration)
                modes_used.add(da_mode)
                decision = str(da_out.get("decision", "approved")).lower()
                if decision not in ("approved", "revision_requested"):
                    decision = "approved"

                db.session.add(
                    AIAgentReview(
                        ai_run_id=run.id,
                        event_id=event.id,
                        iteration_number=iteration,
                        agent_name="devils_advocate",
                        target_agent="all",
                        status="completed",
                        decision=decision,
                        payload=da_out,
                        summary=da_out.get("overall_assessment", "Critical audit completed."),
                        duration_ms=da_ms,
                    )
                )
                run.iterations_used = iteration

                if decision == "approved" or iteration >= max_iters:
                    break

                # Route issues back to responsible agents
                issues = da_out.get("issues", [])
                mm_issues = [i for i in issues if i.get("target_agent") == "mastermind"]
                wh_issues = [i for i in issues if i.get("target_agent") == "workhorse"]

                next_iter = iteration + 1
                if mm_issues:
                    mm_out, mm_rmode, mm_rms = self.mastermind.revise(ctx, mm_out, mm_issues)
                    modes_used.add(mm_rmode)
                    db.session.add(
                        AIAgentReview(
                            ai_run_id=run.id,
                            event_id=event.id,
                            iteration_number=next_iter,
                            agent_name="mastermind",
                            status="completed",
                            decision="revised",
                            payload=mm_out,
                            summary=f"Revised roadmap addressing {len(mm_issues)} audit issue(s).",
                            duration_ms=mm_rms,
                        )
                    )

                if wh_issues or mm_issues:
                    wh_out, wh_rmode, wh_rms = self.workhorse.revise(ctx, mm_out, wh_out, wh_issues or issues)
                    modes_used.add(wh_rmode)
                    db.session.add(
                        AIAgentReview(
                            ai_run_id=run.id,
                            event_id=event.id,
                            iteration_number=next_iter,
                            agent_name="workhorse",
                            status="completed",
                            decision="revised",
                            payload=wh_out,
                            summary=f"Rebalanced execution & budget addressing {len(wh_issues or issues)} audit issue(s).",
                            duration_ms=wh_rms,
                        )
                    )

                iteration = next_iter

            # Persist normalized entities into PostgreSQL
            risk_level = _persist_plan_entities(event, run, mm_out, wh_out, da_out, triggered_by)

            final_decision = str(da_out.get("decision", "approved")).lower()
            has_blocking = any(
                str(i.get("severity", "")).lower() in ("high", "critical")
                for i in da_out.get("issues", [])
            )
            verified = final_decision == "approved" and not has_blocking

            run.provider_mode = "llm" if "llm" in modes_used and "deterministic_fallback" not in modes_used else (
                "hybrid" if "llm" in modes_used else "deterministic_fallback"
            )
            run.status = "completed" if verified else "completed_with_warnings"
            run.final_verdict = "approved" if verified else "warnings_remaining"
            run.summary = da_out.get("overall_assessment", "AI Trio orchestration finished.")
            run.mastermind_output = mm_out
            run.workhorse_output = wh_out
            run.total_duration_ms = int((time.perf_counter() - started_wall) * 1000)
            run.completed_at = utcnow()

            event.latest_ai_run_id = run.id
            event.risk_level = risk_level
            event.ai_verification_status = "verified_by_trio" if verified else "warnings_remaining"
            event.status = "draft"
            event.completion_percentage = 0.0

            # Notify org managers/admins if unresolved high/critical risks remain
            if not verified:
                managers = OrganizationMember.query.filter(
                    OrganizationMember.organization_id == event.organization_id,
                    OrganizationMember.role.in_(("org_admin", "event_manager")),
                    OrganizationMember.is_active.is_(True),
                ).all()
                for m in managers:
                    db.session.add(
                        Notification(
                            organization_id=event.organization_id,
                            user_id=m.user_id,
                            event_id=event.id,
                            type="ai_risk_warning",
                            severity="warning",
                            title=f"AI Review Warnings: {event.name}",
                            message=(
                                f"Devil's Advocate flagged unresolved issues after {run.iterations_used} "
                                f"review iteration(s). Inspect the AI Risk Analysis tab before submitting."
                            ),
                            link=f"/events/{event.id}",
                        )
                    )

            db.session.add(
                AuditLog(
                    organization_id=event.organization_id,
                    user_id=triggered_by,
                    event_id=event.id,
                    action="ai_plan_generated",
                    entity_type="ai_agent_run",
                    entity_id=run.id,
                    details={
                        "provider_mode": run.provider_mode,
                        "iterations_used": run.iterations_used,
                        "final_verdict": run.final_verdict,
                        "risk_level": risk_level,
                    },
                )
            )
            db.session.commit()
            return run

        except Exception as exc:
            db.session.rollback()
            run = AIAgentRun.query.get(run.id)
            if run:
                run.status = "failed"
                run.final_verdict = "failed"
                run.error_message = str(exc)
                run.total_duration_ms = int((time.perf_counter() - started_wall) * 1000)
                run.completed_at = utcnow()
            event_obj = Event.query.get(event.id)
            if event_obj:
                event_obj.status = "draft"
                event_obj.ai_verification_status = "failed"
            db.session.commit()
            raise
