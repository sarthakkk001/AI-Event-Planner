from collections import defaultdict
from datetime import date

from flask import Blueprint, g, jsonify

from app.extensions import db
from app.models import (
    AIAgentRun,
    AuditLog,
    BudgetCategory,
    Event,
    Notification,
    RiskAssessment,
    Task,
)
from app.services.notification_service import sync_smart_notifications
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError
from app.utils.pagination import get_pagination_params, paginate_query

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.get("/dashboard")
@require_auth()
def get_dashboard():
    org_id = g.organization_id
    today = date.today()

    events_query = Event.query.filter_by(organization_id=org_id)
    if g.current_membership.role == "viewer":
        events_query = events_query.filter(
            Event.status.in_(("approved", "in_progress", "completed"))
        )
    events = events_query.order_by(Event.event_date.asc()).all()

    total_events = len(events)
    upcoming_events = [
        e
        for e in events
        if e.event_date >= today and e.status not in ("completed", "cancelled")
    ]
    total_planned_budget = round(sum(float(e.total_budget or 0) for e in events), 2)

    utilizations = []
    for e in events:
        b = float(e.total_budget or 0)
        spent = sum(float(x.amount or 0) for x in e.actual_expenses)
        if b > 0:
            utilizations.append((spent / b) * 100.0)
    avg_budget_utilization = round(sum(utilizations) / len(utilizations), 1) if utilizations else 0.0

    event_ids = [e.id for e in events] or [-1]
    all_tasks = Task.query.filter(Task.event_id.in_(event_ids)).all()
    pending_tasks_count = sum(1 for t in all_tasks if t.status != "completed")
    completed_tasks_count = sum(1 for t in all_tasks if t.status == "completed")
    task_completion_pct = (
        round((completed_tasks_count / len(all_tasks)) * 100.0, 1) if all_tasks else 0.0
    )

    high_risk_events = sum(1 for e in events if e.risk_level in ("high", "critical"))

    # Monthly event distribution
    monthly_counts: dict[str, int] = defaultdict(int)
    for e in events:
        if e.event_date:
            monthly_counts[e.event_date.strftime("%b %Y")] += 1
    monthly_distribution = [
        {"month": m, "events": count} for m, count in monthly_counts.items()
    ]

    # Planned vs Actual budget per event
    planned_vs_actual = []
    for e in events[:8]:
        planned_vs_actual.append(
            {
                "name": e.name[:22] + ("..." if len(e.name) > 22 else ""),
                "planned": float(e.total_budget or 0),
                "actual": round(sum(float(x.amount or 0) for x in e.actual_expenses), 2),
            }
        )

    # Event category distribution
    cat_counts: dict[str, int] = defaultdict(int)
    for e in events:
        cat_counts[e.event_type or "Other"] += 1
    category_distribution = [
        {"name": k, "value": v} for k, v in cat_counts.items()
    ]

    # Budget allocation breakdown across organization
    budget_cats = BudgetCategory.query.filter(BudgetCategory.event_id.in_(event_ids)).all()
    alloc_by_name: dict[str, float] = defaultdict(float)
    for c in budget_cats:
        alloc_by_name[c.name] += float(c.allocated_amount or 0)
    budget_breakdown = [
        {"name": k, "value": round(v, 2)} for k, v in alloc_by_name.items()
    ]

    # Agent review statistics
    runs = AIAgentRun.query.filter(AIAgentRun.event_id.in_(event_ids)).all()
    agent_stats = {
        "total_runs": len(runs),
        "verified_plans": sum(1 for r in runs if r.final_verdict == "approved"),
        "warnings_remaining": sum(1 for r in runs if r.final_verdict == "warnings_remaining"),
        "avg_iterations": round(
            sum(r.iterations_used for r in runs) / len(runs), 2
        )
        if runs
        else 0.0,
        "chart": [
            {"label": "Verified", "count": sum(1 for r in runs if r.final_verdict == "approved")},
            {
                "label": "Warnings",
                "count": sum(1 for r in runs if r.final_verdict == "warnings_remaining"),
            },
            {"label": "Failed", "count": sum(1 for r in runs if r.final_verdict == "failed")},
        ],
    }

    # Pending approvals
    pending_approvals = [
        e.to_dict() for e in events if e.status == "awaiting_approval"
    ]

    # High-priority tasks
    high_priority_tasks = []
    for t in (
        Task.query.filter(
            Task.event_id.in_(event_ids),
            Task.status != "completed",
            Task.priority.in_(("critical", "high")),
        )
        .order_by(Task.due_date.asc().nullslast())
        .limit(8)
        .all()
    ):
        td = t.to_dict()
        td["event_name"] = t.event.name
        high_priority_tasks.append(td)

    # Recent activities from audit logs
    recent_activities = [
        a.to_dict()
        for a in AuditLog.query.filter_by(organization_id=org_id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
        .all()
    ]

    # AI-generated recommendations from open risks & latest runs
    open_risks = (
        RiskAssessment.query.filter(
            RiskAssessment.event_id.in_(event_ids), RiskAssessment.status == "open"
        )
        .order_by(RiskAssessment.id.desc())
        .limit(6)
        .all()
    )
    ai_recommendations = [
        {
            "event_id": r.event_id,
            "event_name": r.event.name,
            "severity": r.severity,
            "title": r.title,
            "recommendation": r.recommended_correction or r.description,
        }
        for r in open_risks
    ]

    # Overlapping date conflicts across org
    date_groups: dict[str, list[Event]] = defaultdict(list)
    for e in upcoming_events:
        date_groups[e.event_date.isoformat()].append(e)
    date_conflicts = [
        {"date": d, "events": [{"id": x.id, "name": x.name} for x in grp]}
        for d, grp in date_groups.items()
        if len(grp) > 1
    ]

    return (
        jsonify(
            {
                "kpis": {
                    "total_events": total_events,
                    "upcoming_events": len(upcoming_events),
                    "total_planned_budget": total_planned_budget,
                    "avg_budget_utilization": avg_budget_utilization,
                    "pending_tasks": pending_tasks_count,
                    "high_risk_events": high_risk_events,
                    "task_completion_pct": task_completion_pct,
                },
                "charts": {
                    "monthly_events": monthly_distribution,
                    "planned_vs_actual": planned_vs_actual,
                    "task_completion": {
                        "completed": completed_tasks_count,
                        "pending": pending_tasks_count,
                        "percentage": task_completion_pct,
                    },
                    "category_distribution": category_distribution,
                    "budget_breakdown": budget_breakdown,
                    "agent_stats": agent_stats,
                },
                "upcoming_events": [e.to_dict() for e in upcoming_events[:6]],
                "recent_activities": recent_activities,
                "pending_approvals": pending_approvals,
                "high_priority_tasks": high_priority_tasks,
                "ai_recommendations": ai_recommendations,
                "date_conflicts": date_conflicts,
            }
        ),
        200,
    )


@dashboard_bp.get("/notifications")
@require_auth()
def list_notifications():
    sync_smart_notifications(g.organization_id, g.current_user.id)
    items = (
        Notification.query.filter_by(
            organization_id=g.organization_id, user_id=g.current_user.id
        )
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    unread_count = sum(1 for n in items if not n.is_read)
    return jsonify({"notifications": [n.to_dict() for n in items], "unread_count": unread_count}), 200


@dashboard_bp.put("/notifications/<int:notif_id>/read")
@require_auth()
def mark_notification_read(notif_id: int):
    notif = Notification.query.filter_by(
        id=notif_id,
        organization_id=g.organization_id,
        user_id=g.current_user.id,
    ).first()
    if not notif:
        raise APIError("Notification not found", 404)
    notif.is_read = True
    db.session.commit()
    return jsonify({"notification": notif.to_dict()}), 200


@dashboard_bp.put("/notifications/read-all")
@require_auth()
def mark_all_notifications_read():
    Notification.query.filter_by(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        is_read=False,
    ).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read"}), 200


@dashboard_bp.get("/audit-logs")
@require_auth(("org_admin", "event_manager"))
def list_audit_logs():
    page, per_page = get_pagination_params(default_per_page=30)
    query = AuditLog.query.filter_by(organization_id=g.organization_id).order_by(
        AuditLog.created_at.desc()
    )
    items, meta = paginate_query(query, page, per_page)
    return jsonify({"audit_logs": [a.to_dict() for a in items], "pagination": meta}), 200
