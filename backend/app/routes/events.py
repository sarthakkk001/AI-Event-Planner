from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy import or_

from app.extensions import db, limiter
from app.models import (
    AIAgentRun,
    Approval,
    Comment,
    Event,
    EventRequirement,
    Resource,
    RiskAssessment,
    Schedule,
    Vendor,
)
from app.orchestration import TrioCoordinator
from app.schemas import ApprovalActionSchema, CommentCreateSchema, EventCreateSchema, EventUpdateSchema
from app.services.audit_service import record_audit
from app.services.notification_service import notify_roles, notify_user
from app.services.report_service import (
    build_event_report_json,
    export_budget_csv,
    export_event_pdf,
    export_tasks_csv,
)
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError
from app.utils.pagination import get_pagination_params, paginate_query

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


def _get_org_event(event_id: int) -> Event:
    ev = Event.query.filter_by(id=event_id, organization_id=g.organization_id).first()
    if not ev:
        raise APIError("Event not found", 404)
    # Viewers see approved/in_progress/completed events or all? Prompt: "View approved event plans."
    # Allow viewing approved, in_progress, completed plans (and summary list)
    return ev


def _detect_date_conflicts(event: Event) -> list[dict]:
    overlapping = Event.query.filter(
        Event.organization_id == event.organization_id,
        Event.id != event.id,
        Event.event_date == event.event_date,
        Event.status != "cancelled",
    ).all()
    return [
        {
            "event_id": other.id,
            "name": other.name,
            "location": other.location,
            "start_time": other.start_time,
            "end_time": other.end_time,
        }
        for other in overlapping
    ]


@events_bp.get("")
@require_auth()
def list_events():
    page, per_page = get_pagination_params(default_per_page=20)
    query = Event.query.filter_by(organization_id=g.organization_id)

    if g.current_membership.role == "viewer":
        query = query.filter(Event.status.in_(("approved", "in_progress", "completed")))

    status_filter = request.args.get("status")
    if status_filter:
        query = query.filter(Event.status == status_filter)

    type_filter = request.args.get("event_type")
    if type_filter:
        query = query.filter(Event.event_type == type_filter)

    q = (request.args.get("q") or "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(Event.name.ilike(like), Event.location.ilike(like), Event.category.ilike(like))
        )

    sort_by = request.args.get("sort", "event_date")
    if sort_by == "created_at":
        query = query.order_by(Event.created_at.desc())
    else:
        query = query.order_by(Event.event_date.asc(), Event.id.desc())

    items, meta = paginate_query(query, page, per_page)
    results = []
    for ev in items:
        d = ev.to_dict()
        d["date_conflicts"] = _detect_date_conflicts(ev)
        results.append(d)

    return jsonify({"events": results, "pagination": meta}), 200


@events_bp.post("")
@require_auth(("org_admin", "event_manager"))
def create_event():
    data = EventCreateSchema.model_validate(request.get_json(silent=True) or {})
    ev = Event(
        organization_id=g.organization_id,
        created_by=g.current_user.id,
        name=data.name.strip(),
        category=data.category.strip(),
        event_type=data.event_type.strip(),
        description=data.description,
        event_date=data.event_date,
        start_time=data.start_time,
        end_time=data.end_time,
        location=data.location.strip(),
        expected_guests=data.expected_guests,
        total_budget=data.total_budget,
        currency=data.currency.upper(),
        budget_flexibility=data.budget_flexibility,
        priority_mode=data.priority_mode,
        status="draft",
    )
    db.session.add(ev)
    db.session.flush()

    req_data = data.requirements.model_dump() if data.requirements else {}
    db.session.add(EventRequirement(event_id=ev.id, **req_data))

    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="event_created",
        entity_type="event",
        entity_id=ev.id,
        details={"name": ev.name, "event_type": ev.event_type, "total_budget": float(ev.total_budget)},
    )
    db.session.commit()
    res = ev.to_dict(include_details=True)
    res["date_conflicts"] = _detect_date_conflicts(ev)
    return jsonify({"event": res}), 201


@events_bp.get("/<int:event_id>")
@require_auth()
def get_event(event_id: int):
    ev = _get_org_event(event_id)
    if g.current_membership.role == "viewer" and ev.status not in (
        "approved",
        "in_progress",
        "completed",
    ):
        raise APIError("Viewers can only access approved event plans", 403)
    res = ev.to_dict(include_details=True)
    res["date_conflicts"] = _detect_date_conflicts(ev)
    return jsonify({"event": res}), 200


@events_bp.put("/<int:event_id>")
@require_auth(("org_admin", "event_manager"))
def update_event(event_id: int):
    ev = _get_org_event(event_id)
    data = EventUpdateSchema.model_validate(request.get_json(silent=True) or {})

    for field in (
        "name",
        "category",
        "event_type",
        "description",
        "event_date",
        "start_time",
        "end_time",
        "location",
        "expected_guests",
        "total_budget",
        "currency",
        "budget_flexibility",
        "priority_mode",
        "status",
    ):
        val = getattr(data, field)
        if val is not None:
            setattr(ev, field, val)

    if data.requirements is not None:
        req = ev.requirements or EventRequirement(event_id=ev.id)
        for k, v in data.requirements.model_dump().items():
            setattr(req, k, v)
        db.session.add(req)

    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="event_updated",
        entity_type="event",
        entity_id=ev.id,
        details={"status": ev.status},
    )
    db.session.commit()
    return jsonify({"event": ev.to_dict(include_details=True)}), 200


@events_bp.delete("/<int:event_id>")
@require_auth(("org_admin", "event_manager"))
def delete_event(event_id: int):
    ev = _get_org_event(event_id)
    ev_name = ev.name
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        action="event_deleted",
        entity_type="event",
        entity_id=ev.id,
        details={"name": ev_name},
    )
    db.session.delete(ev)
    db.session.commit()
    return jsonify({"message": f"Event '{ev_name}' deleted"}), 200


@events_bp.post("/<int:event_id>/duplicate")
@require_auth(("org_admin", "event_manager"))
def duplicate_event(event_id: int):
    src = _get_org_event(event_id)
    copy_ev = Event(
        organization_id=g.organization_id,
        created_by=g.current_user.id,
        name=f"{src.name} (Copy)"[:200],
        category=src.category,
        event_type=src.event_type,
        description=src.description,
        event_date=src.event_date,
        start_time=src.start_time,
        end_time=src.end_time,
        location=src.location,
        expected_guests=src.expected_guests,
        total_budget=src.total_budget,
        currency=src.currency,
        budget_flexibility=src.budget_flexibility,
        priority_mode=src.priority_mode,
        status="draft",
    )
    db.session.add(copy_ev)
    db.session.flush()

    if src.requirements:
        req_dict = src.requirements.to_dict()
        req_dict.pop("id", None)
        req_dict.pop("event_id", None)
        db.session.add(EventRequirement(event_id=copy_ev.id, **req_dict))

    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=copy_ev.id,
        action="event_duplicated",
        entity_type="event",
        entity_id=copy_ev.id,
        details={"source_event_id": src.id},
    )
    db.session.commit()
    return jsonify({"event": copy_ev.to_dict(include_details=True)}), 201


@events_bp.post("/<int:event_id>/generate-plan")
@require_auth(("org_admin", "event_manager"))
@limiter.limit("15 per minute")
def generate_event_plan(event_id: int):
    ev = _get_org_event(event_id)
    body = request.get_json(silent=True) or {}
    coordinator = TrioCoordinator()
    run = coordinator.execute_for_event(
        event=ev,
        triggered_by=g.current_user.id,
        max_iterations=body.get("max_iterations"),
    )
    return jsonify({"run": run.to_dict(include_reviews=True), "event": ev.to_dict(include_details=True)}), 200


@events_bp.get("/<int:event_id>/plan")
@require_auth()
def get_event_plan(event_id: int):
    ev = _get_org_event(event_id)
    if g.current_membership.role == "viewer" and ev.status not in (
        "approved",
        "in_progress",
        "completed",
    ):
        raise APIError("Viewers can only access approved event plans", 403)

    latest_run = AIAgentRun.query.get(ev.latest_ai_run_id) if ev.latest_ai_run_id else None
    comments = (
        Comment.query.filter_by(event_id=ev.id, task_id=None)
        .order_by(Comment.created_at.desc())
        .limit(50)
        .all()
    )
    approvals = Approval.query.filter_by(event_id=ev.id).order_by(Approval.created_at.desc()).all()

    total_budget = float(ev.total_budget or 0)
    allocated = sum(float(c.allocated_amount or 0) for c in ev.budget_categories)
    estimated = sum(float(i.estimated_cost or 0) for i in ev.budget_items)
    actual_spent = sum(float(e.amount or 0) for e in ev.actual_expenses)

    return (
        jsonify(
            {
                "event": ev.to_dict(include_details=True),
                "date_conflicts": _detect_date_conflicts(ev),
                "latest_ai_run": latest_run.to_dict(include_reviews=True) if latest_run else None,
                "schedules": [s.to_dict() for s in ev.schedules],
                "tasks": [t.to_dict() for t in ev.tasks],
                "budget": {
                    "currency": ev.currency,
                    "total_budget": total_budget,
                    "allocated_budget": round(allocated, 2),
                    "estimated_total": round(estimated, 2),
                    "actual_spent": round(actual_spent, 2),
                    "remaining_budget": round(total_budget - actual_spent, 2),
                    "categories": [c.to_dict() for c in ev.budget_categories],
                    "items": [i.to_dict() for i in ev.budget_items],
                    "actual_expenses": [e.to_dict() for e in ev.actual_expenses],
                },
                "risks": [r.to_dict() for r in ev.risks],
                "resources": [r.to_dict() for r in ev.resources],
                "vendors": [v.to_dict() for v in ev.vendors],
                "approvals": [a.to_dict() for a in approvals],
                "comments": [c.to_dict() for c in comments],
            }
        ),
        200,
    )


@events_bp.post("/<int:event_id>/schedules")
@require_auth(("org_admin", "event_manager"))
def add_schedule_slot(event_id: int):
    ev = _get_org_event(event_id)
    body = request.get_json(silent=True) or {}
    if not body.get("title") or not body.get("start_time") or not body.get("end_time"):
        raise APIError("title, start_time, and end_time are required", 400)

    slot = Schedule(
        event_id=ev.id,
        title=str(body["title"])[:200],
        description=body.get("description", ""),
        start_time=str(body["start_time"])[:32],
        end_time=str(body["end_time"])[:32],
        phase=str(body.get("phase", "Program"))[:80],
        owner_role=str(body.get("owner_role", "Event Manager"))[:100],
        is_milestone=bool(body.get("is_milestone", False)),
        sort_order=len(ev.schedules),
    )
    db.session.add(slot)
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="schedule_created",
        entity_type="schedule",
    )
    db.session.commit()
    return jsonify({"schedule": slot.to_dict()}), 201


@events_bp.put("/<int:event_id>/schedules/<int:schedule_id>")
@require_auth(("org_admin", "event_manager"))
def update_schedule_slot(event_id: int, schedule_id: int):
    ev = _get_org_event(event_id)
    slot = Schedule.query.filter_by(id=schedule_id, event_id=ev.id).first()
    if not slot:
        raise APIError("Schedule slot not found", 404)

    body = request.get_json(silent=True) or {}
    for field in ("title", "description", "start_time", "end_time", "phase", "owner_role", "is_milestone", "assigned_user_id"):
        if field in body:
            setattr(slot, field, body[field])
    db.session.commit()
    return jsonify({"schedule": slot.to_dict()}), 200


@events_bp.delete("/<int:event_id>/schedules/<int:schedule_id>")
@require_auth(("org_admin", "event_manager"))
def delete_schedule_slot(event_id: int, schedule_id: int):
    ev = _get_org_event(event_id)
    slot = Schedule.query.filter_by(id=schedule_id, event_id=ev.id).first()
    if not slot:
        raise APIError("Schedule slot not found", 404)
    db.session.delete(slot)
    db.session.commit()
    return jsonify({"message": "Schedule slot removed"}), 200


@events_bp.put("/<int:event_id>/risks/<int:risk_id>")
@require_auth(("org_admin", "event_manager"))
def update_risk_status(event_id: int, risk_id: int):
    ev = _get_org_event(event_id)
    risk = RiskAssessment.query.filter_by(id=risk_id, event_id=ev.id).first()
    if not risk:
        raise APIError("Risk assessment not found", 404)
    body = request.get_json(silent=True) or {}
    new_status = body.get("status")
    if new_status not in RiskAssessment.VALID_STATUSES:
        raise APIError("Invalid risk status", 400)
    risk.status = new_status
    risk.resolved_by = g.current_user.id if new_status in ("mitigated", "resolved") else None
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="risk_status_updated",
        entity_type="risk_assessment",
        entity_id=risk.id,
        details={"status": new_status},
    )
    db.session.commit()
    return jsonify({"risk": risk.to_dict()}), 200


@events_bp.put("/<int:event_id>/resources/<int:resource_id>")
@require_auth(("org_admin", "event_manager", "team_member"))
def update_resource(event_id: int, resource_id: int):
    ev = _get_org_event(event_id)
    res = Resource.query.filter_by(id=resource_id, event_id=ev.id).first()
    if not res:
        raise APIError("Resource not found", 404)
    body = request.get_json(silent=True) or {}
    for field in ("status", "quantity", "assigned_to_role", "notes"):
        if field in body:
            setattr(res, field, body[field])
    db.session.commit()
    return jsonify({"resource": res.to_dict()}), 200


@events_bp.put("/<int:event_id>/vendors/<int:vendor_id>")
@require_auth(("org_admin", "event_manager"))
def update_vendor(event_id: int, vendor_id: int):
    ev = _get_org_event(event_id)
    ven = Vendor.query.filter_by(id=vendor_id, event_id=ev.id).first()
    if not ven:
        raise APIError("Vendor not found", 404)
    body = request.get_json(silent=True) or {}
    for field in ("status", "contact_info", "estimated_cost", "notes"):
        if field in body:
            setattr(ven, field, body[field])
    db.session.commit()
    return jsonify({"vendor": ven.to_dict()}), 200


@events_bp.get("/<int:event_id>/comments")
@require_auth()
def list_comments(event_id: int):
    ev = _get_org_event(event_id)
    comments = Comment.query.filter_by(event_id=ev.id).order_by(Comment.created_at.desc()).all()
    return jsonify({"comments": [c.to_dict() for c in comments]}), 200


@events_bp.post("/<int:event_id>/comments")
@require_auth(("org_admin", "event_manager", "team_member"))
def add_comment(event_id: int):
    ev = _get_org_event(event_id)
    data = CommentCreateSchema.model_validate(request.get_json(silent=True) or {})
    comment = Comment(
        event_id=ev.id,
        task_id=data.task_id,
        user_id=g.current_user.id,
        content=data.content.strip(),
        is_issue_report=data.is_issue_report,
    )
    db.session.add(comment)
    if data.is_issue_report:
        notify_roles(
            organization_id=g.organization_id,
            roles=("org_admin", "event_manager"),
            notif_type="issue_reported",
            title=f"Issue Reported on {ev.name}",
            message=f"{g.current_user.full_name}: {data.content[:140]}",
            severity="warning",
            event_id=ev.id,
            link=f"/events/{ev.id}",
        )
    db.session.commit()
    return jsonify({"comment": comment.to_dict()}), 201


@events_bp.post("/<int:event_id>/submit")
@require_auth(("org_admin", "event_manager"))
def submit_for_approval(event_id: int):
    ev = _get_org_event(event_id)
    data = ApprovalActionSchema.model_validate(request.get_json(silent=True) or {})
    prev_status = ev.status
    ev.status = "awaiting_approval"

    approval = Approval(
        event_id=ev.id,
        submitted_by=g.current_user.id,
        action="submitted",
        comment=data.comment or "Submitted for organization approval.",
        status_before=prev_status,
        status_after="awaiting_approval",
    )
    db.session.add(approval)
    notify_roles(
        organization_id=g.organization_id,
        roles=("org_admin",),
        notif_type="approval_pending",
        title=f"Approval Requested: {ev.name}",
        message=f"{g.current_user.full_name} submitted '{ev.name}' for executive approval.",
        severity="info",
        event_id=ev.id,
        link=f"/events/{ev.id}",
    )
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="event_submitted_for_approval",
        entity_type="event",
        entity_id=ev.id,
    )
    db.session.commit()
    return jsonify({"event": ev.to_dict(), "approval": approval.to_dict()}), 200


@events_bp.post("/<int:event_id>/approve")
@require_auth(("org_admin",))
def approve_event(event_id: int):
    ev = _get_org_event(event_id)
    data = ApprovalActionSchema.model_validate(request.get_json(silent=True) or {})
    prev_status = ev.status
    ev.status = "approved"

    approval = Approval(
        event_id=ev.id,
        submitted_by=ev.created_by,
        reviewer_id=g.current_user.id,
        action="approved",
        comment=data.comment or "Approved for execution.",
        status_before=prev_status,
        status_after="approved",
    )
    db.session.add(approval)
    if ev.created_by:
        notify_user(
            organization_id=g.organization_id,
            user_id=ev.created_by,
            notif_type="event_approved",
            title=f"Event Approved: {ev.name}",
            message=f"{g.current_user.full_name} approved '{ev.name}'.",
            severity="info",
            event_id=ev.id,
            link=f"/events/{ev.id}",
        )
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="event_approved",
        entity_type="event",
        entity_id=ev.id,
        details={"comment": data.comment},
    )
    db.session.commit()
    return jsonify({"event": ev.to_dict(), "approval": approval.to_dict()}), 200


@events_bp.post("/<int:event_id>/request-revision")
@require_auth(("org_admin",))
def request_revision(event_id: int):
    ev = _get_org_event(event_id)
    data = ApprovalActionSchema.model_validate(request.get_json(silent=True) or {})
    if not data.comment or not data.comment.strip():
        raise APIError("Please provide revision feedback in comment", 400)

    prev_status = ev.status
    ev.status = "draft"

    approval = Approval(
        event_id=ev.id,
        submitted_by=ev.created_by,
        reviewer_id=g.current_user.id,
        action="revision_requested",
        comment=data.comment.strip(),
        status_before=prev_status,
        status_after="draft",
    )
    db.session.add(approval)
    if ev.created_by:
        notify_user(
            organization_id=g.organization_id,
            user_id=ev.created_by,
            notif_type="revision_requested",
            title=f"Revision Requested: {ev.name}",
            message=f"{g.current_user.full_name}: {data.comment.strip()}",
            severity="warning",
            event_id=ev.id,
            link=f"/events/{ev.id}",
        )
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="event_revision_requested",
        entity_type="event",
        entity_id=ev.id,
        details={"comment": data.comment.strip()},
    )
    db.session.commit()
    return jsonify({"event": ev.to_dict(), "approval": approval.to_dict()}), 200


@events_bp.get("/<int:event_id>/report")
@require_auth()
def get_event_report(event_id: int):
    ev = _get_org_event(event_id)
    return jsonify(build_event_report_json(ev)), 200


@events_bp.get("/<int:event_id>/export")
@require_auth()
def export_event(event_id: int):
    ev = _get_org_event(event_id)
    fmt = (request.args.get("format") or "pdf").lower()

    if fmt in ("pdf", "executive_pdf"):
        pdf_bytes = export_event_pdf(ev, mode="full")
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="event-{ev.id}-plan.pdf"'},
        )
    if fmt == "risk_pdf":
        pdf_bytes = export_event_pdf(ev, mode="risk")
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="event-{ev.id}-risk-report.pdf"'},
        )
    if fmt == "budget_csv":
        csv_text = export_budget_csv(ev)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="event-{ev.id}-budget.csv"'},
        )
    if fmt == "tasks_csv":
        csv_text = export_tasks_csv(ev)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="event-{ev.id}-tasks.csv"'},
        )
    raise APIError("Unsupported export format. Use pdf, risk_pdf, budget_csv, or tasks_csv.", 400)
