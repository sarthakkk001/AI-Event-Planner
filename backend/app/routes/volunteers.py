from datetime import date
from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from app.extensions import db
from app.models import (
    AIAgentRun,
    ActualExpense,
    BudgetCategory,
    Event,
    VolunteerApplication,
    VolunteerOpportunity,
)
from app.models.base import utcnow
from app.schemas import (
    VolunteerApplySchema,
    VolunteerOpportunityCreateSchema,
    VolunteerOpportunityUpdateSchema,
    VolunteerReviewSchema,
)
from app.services.audit_service import record_audit
from app.services.notification_service import evaluate_budget_alert, notify_roles, notify_user
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError

volunteers_bp = Blueprint("volunteers", __name__, url_prefix="/api")


def _get_org_event(event_id: int) -> Event:
    ev = Event.query.filter_by(id=event_id, organization_id=g.organization_id).first()
    if not ev:
        raise APIError("Event not found", 404)
    return ev


@volunteers_bp.get("/volunteers/marketplace")
@require_auth()
def list_marketplace():
    """Browse open paid volunteer shifts across all verified organizations."""
    query = (
        VolunteerOpportunity.query.join(Event)
        .filter(
            VolunteerOpportunity.is_public.is_(True),
            VolunteerOpportunity.status == "open",
            Event.status != "cancelled",
        )
    )

    q = (request.args.get("q") or "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                VolunteerOpportunity.title.ilike(like),
                VolunteerOpportunity.role_category.ilike(like),
                VolunteerOpportunity.skills_required.ilike(like),
                Event.name.ilike(like),
                Event.location.ilike(like),
            )
        )

    category = (request.args.get("category") or "").strip()
    if category:
        query = query.filter(VolunteerOpportunity.role_category == category)

    min_stipend = request.args.get("min_stipend")
    if min_stipend:
        try:
            query = query.filter(VolunteerOpportunity.stipend_amount >= float(min_stipend))
        except ValueError:
            pass

    opportunities = query.order_by(
        VolunteerOpportunity.shift_date.asc(), VolunteerOpportunity.stipend_amount.desc()
    ).all()

    my_apps = VolunteerApplication.query.filter_by(user_id=g.current_user.id).all()
    my_app_by_opp = {a.opportunity_id: a for a in my_apps}

    results = []
    for opp in opportunities:
        d = opp.to_dict()
        my_app = my_app_by_opp.get(opp.id)
        d["my_application"] = my_app.to_dict() if my_app else None
        results.append(d)

    return jsonify({"opportunities": results}), 200


@volunteers_bp.get("/volunteers/my-applications")
@require_auth()
def my_volunteer_applications():
    """View user's volunteer applications and stipend earnings wallet."""
    apps = (
        VolunteerApplication.query.filter_by(user_id=g.current_user.id)
        .order_by(VolunteerApplication.created_at.desc())
        .all()
    )

    total_earned = round(
        sum(float(a.payout_amount or 0) for a in apps if a.payout_status == "paid"), 2
    )
    pending_payout = round(
        sum(
            float(a.payout_amount or 0)
            for a in apps
            if a.status in ("accepted", "completed") and a.payout_status != "paid"
        ),
        2,
    )
    completed_shifts = sum(1 for a in apps if a.status == "completed")
    accepted_shifts = sum(1 for a in apps if a.status in ("accepted", "completed"))

    return (
        jsonify(
            {
                "applications": [a.to_dict() for a in apps],
                "wallet": {
                    "total_earned": total_earned,
                    "pending_payout": pending_payout,
                    "completed_shifts": completed_shifts,
                    "accepted_shifts": accepted_shifts,
                    "total_applications": len(apps),
                },
            }
        ),
        200,
    )


@volunteers_bp.post("/volunteers/opportunities/<int:opp_id>/apply")
@require_auth()
def apply_for_opportunity(opp_id: int):
    opp = VolunteerOpportunity.query.get(opp_id)
    if not opp or (not opp.is_public and opp.organization_id != g.organization_id):
        raise APIError("Volunteer opportunity not found", 404)
    if opp.status != "open":
        raise APIError("This volunteer shift is no longer accepting applications", 400)

    d = opp.to_dict()
    if d["slots_remaining"] <= 0:
        raise APIError("All volunteer slots for this shift are filled", 400)

    existing = VolunteerApplication.query.filter_by(
        opportunity_id=opp.id, user_id=g.current_user.id
    ).first()
    if existing and existing.status != "withdrawn":
        raise APIError("You have already applied to this shift", 409)

    data = VolunteerApplySchema.model_validate(request.get_json(silent=True) or {})
    if existing and existing.status == "withdrawn":
        app_row = existing
        app_row.status = "pending"
        app_row.applicant_pitch = data.applicant_pitch
        app_row.skills = data.skills
        app_row.phone = data.phone
    else:
        app_row = VolunteerApplication(
            opportunity_id=opp.id,
            event_id=opp.event_id,
            user_id=g.current_user.id,
            applicant_pitch=data.applicant_pitch,
            skills=data.skills,
            phone=data.phone,
            status="pending",
            payout_status="unpaid",
            payout_amount=opp.stipend_amount,
        )
        db.session.add(app_row)

    notify_roles(
        organization_id=opp.organization_id,
        roles=("org_admin", "event_manager"),
        notif_type="volunteer_application",
        title=f"New Volunteer Applicant: {opp.title[:70]}",
        message=f"{g.current_user.full_name} applied for '{opp.title}' ({opp.currency} {float(opp.stipend_amount):,.0f}).",
        severity="info",
        event_id=opp.event_id,
        link=f"/events/{opp.event_id}",
    )
    db.session.commit()
    return jsonify({"application": app_row.to_dict()}), 201


@volunteers_bp.put("/volunteers/applications/<int:app_id>/withdraw")
@require_auth()
def withdraw_application(app_id: int):
    app_row = VolunteerApplication.query.filter_by(
        id=app_id, user_id=g.current_user.id
    ).first()
    if not app_row:
        raise APIError("Application not found", 404)
    if app_row.status != "pending":
        raise APIError("Only pending applications can be withdrawn", 400)
    app_row.status = "withdrawn"
    db.session.commit()
    return jsonify({"application": app_row.to_dict()}), 200


@volunteers_bp.get("/events/<int:event_id>/volunteers")
@require_auth()
def list_event_volunteers(event_id: int):
    ev = _get_org_event(event_id)
    opps = (
        VolunteerOpportunity.query.filter_by(event_id=ev.id)
        .order_by(VolunteerOpportunity.id.asc())
        .all()
    )
    return jsonify({"opportunities": [o.to_dict(include_applications=True) for o in opps]}), 200


@volunteers_bp.post("/events/<int:event_id>/volunteers")
@require_auth(("org_admin", "event_manager"))
def create_event_volunteer_shift(event_id: int):
    ev = _get_org_event(event_id)
    data = VolunteerOpportunityCreateSchema.model_validate(request.get_json(silent=True) or {})
    opp = VolunteerOpportunity(
        event_id=ev.id,
        organization_id=ev.organization_id,
        created_by=g.current_user.id,
        title=data.title.strip(),
        role_category=data.role_category.strip(),
        description=data.description,
        skills_required=data.skills_required,
        shift_date=data.shift_date or ev.event_date,
        start_time=data.start_time,
        end_time=data.end_time,
        shift_hours=data.shift_hours,
        slots_total=data.slots_total,
        stipend_amount=round(float(data.stipend_amount), 2),
        currency=(data.currency or ev.currency or "USD").upper(),
        is_public=data.is_public,
        status="open",
    )
    db.session.add(opp)
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="volunteer_shift_published",
        entity_type="volunteer_opportunity",
        details={"title": opp.title, "stipend": float(opp.stipend_amount), "slots": opp.slots_total},
    )
    db.session.commit()
    return jsonify({"opportunity": opp.to_dict(include_applications=True)}), 201


@volunteers_bp.post("/events/<int:event_id>/volunteers/from-ai")
@require_auth(("org_admin", "event_manager"))
def publish_shifts_from_workhorse_ai(event_id: int):
    """Auto-generate paid volunteer shifts directly from Workhorse AI's staffing_plan."""
    ev = _get_org_event(event_id)
    latest_run = AIAgentRun.query.get(ev.latest_ai_run_id) if ev.latest_ai_run_id else None
    staffing_plan = (latest_run.workhorse_output or {}).get("staffing_plan", []) if latest_run else []
    if not staffing_plan:
        raise APIError("Run The Agent Trio AI plan first to generate a staffing plan", 400)

    existing_titles = {o.title.lower() for o in ev.volunteer_opportunities}
    total_budget = float(ev.total_budget or 15000)
    # Allocate up to ~6% of event budget for on-demand paid volunteer stipends
    stipend_pool = max(600.0, min(8000.0, total_budget * 0.06))
    total_headcount = max(1, sum(int(s.get("headcount", 1) or 1) for s in staffing_plan))
    base_per_person = round(max(45.0, min(220.0, stipend_pool / total_headcount)), 0)

    created = []
    for role_item in staffing_plan:
        role_title = str(role_item.get("role", "Event Crew"))[:180]
        if role_title.lower() in existing_titles:
            continue
        headcount = max(1, int(role_item.get("headcount", 1) or 1))
        hours = float(role_item.get("shift_hours", 8) or 8)
        cat = (
            "Audio-Visual"
            if "av" in role_title.lower() or "tech" in role_title.lower()
            else "Security & Safety"
            if "security" in role_title.lower() or "safety" in role_title.lower()
            else "Hospitality"
            if "registration" in role_title.lower() or "hospitality" in role_title.lower()
            else "Operations"
        )
        opp = VolunteerOpportunity(
            event_id=ev.id,
            organization_id=ev.organization_id,
            created_by=g.current_user.id,
            title=role_title,
            role_category=cat,
            description=role_item.get("responsibilities", "Support on-site event execution."),
            skills_required="Punctuality, team coordination, event operations",
            shift_date=ev.event_date,
            start_time=ev.start_time,
            end_time=ev.end_time,
            shift_hours=hours,
            slots_total=headcount,
            stipend_amount=round(base_per_person * (hours / 8.0), 0),
            currency=ev.currency,
            is_public=True,
            status="open",
        )
        db.session.add(opp)
        created.append(opp)

    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="volunteer_shifts_imported_from_ai",
        entity_type="event",
        entity_id=ev.id,
        details={"shifts_created": len(created)},
    )
    db.session.commit()
    return (
        jsonify(
            {
                "created_count": len(created),
                "opportunities": [o.to_dict(include_applications=True) for o in ev.volunteer_opportunities],
            }
        ),
        201,
    )


@volunteers_bp.put("/volunteers/opportunities/<int:opp_id>")
@require_auth(("org_admin", "event_manager"))
def update_opportunity(opp_id: int):
    opp = VolunteerOpportunity.query.filter_by(
        id=opp_id, organization_id=g.organization_id
    ).first()
    if not opp:
        raise APIError("Volunteer opportunity not found", 404)

    data = VolunteerOpportunityUpdateSchema.model_validate(request.get_json(silent=True) or {})
    for field in ("title", "role_category", "description", "skills_required", "slots_total", "stipend_amount", "is_public", "status"):
        val = getattr(data, field)
        if val is not None:
            setattr(opp, field, val)
    db.session.commit()
    return jsonify({"opportunity": opp.to_dict(include_applications=True)}), 200


@volunteers_bp.delete("/volunteers/opportunities/<int:opp_id>")
@require_auth(("org_admin", "event_manager"))
def delete_opportunity(opp_id: int):
    opp = VolunteerOpportunity.query.filter_by(
        id=opp_id, organization_id=g.organization_id
    ).first()
    if not opp:
        raise APIError("Volunteer opportunity not found", 404)
    db.session.delete(opp)
    db.session.commit()
    return jsonify({"message": "Volunteer shift deleted"}), 200


@volunteers_bp.put("/volunteers/applications/<int:app_id>/review")
@require_auth(("org_admin", "event_manager"))
def review_application(app_id: int):
    app_row = (
        VolunteerApplication.query.join(VolunteerOpportunity)
        .filter(
            VolunteerApplication.id == app_id,
            VolunteerOpportunity.organization_id == g.organization_id,
        )
        .first()
    )
    if not app_row:
        raise APIError("Application not found", 404)

    data = VolunteerReviewSchema.model_validate(request.get_json(silent=True) or {})
    opp = app_row.opportunity

    if data.action == "accept":
        if opp.to_dict()["slots_remaining"] <= 0 and app_row.status != "accepted":
            raise APIError("No remaining slots in this volunteer shift", 400)
        app_row.status = "accepted"
        app_row.payout_status = "pending_payout"
        app_row.payout_amount = opp.stipend_amount
    else:
        app_row.status = "rejected"
        app_row.payout_status = "unpaid"

    app_row.reviewed_by = g.current_user.id
    app_row.reviewed_at = utcnow()
    db.session.flush()

    # Auto-update opportunity status if all slots filled
    if opp.to_dict()["slots_remaining"] == 0 and opp.status == "open":
        opp.status = "filled"

    notify_user(
        organization_id=opp.organization_id,
        user_id=app_row.user_id,
        notif_type="volunteer_application_reviewed",
        title=f"Shift {app_row.status.title()}: {opp.title[:70]}",
        message=(
            f"Your application for '{opp.title}' on {opp.event.name} was {app_row.status}."
            + (f" Stipend: {opp.currency} {float(opp.stipend_amount):,.2f}." if data.action == "accept" else "")
        ),
        severity="info" if data.action == "accept" else "warning",
        event_id=opp.event_id,
        link="/my-shifts",
    )
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=opp.event_id,
        action=f"volunteer_application_{app_row.status}",
        entity_type="volunteer_application",
        entity_id=app_row.id,
        details={"applicant_id": app_row.user_id, "shift": opp.title},
    )
    db.session.commit()
    return jsonify({"application": app_row.to_dict(), "opportunity": opp.to_dict(include_applications=True)}), 200


@volunteers_bp.post("/volunteers/applications/<int:app_id>/payout")
@require_auth(("org_admin", "event_manager"))
def approve_shift_payout(app_id: int):
    """Mark shift completed, release volunteer stipend, and sync directly to event ActualExpense ledger."""
    app_row = (
        VolunteerApplication.query.join(VolunteerOpportunity)
        .filter(
            VolunteerApplication.id == app_id,
            VolunteerOpportunity.organization_id == g.organization_id,
        )
        .first()
    )
    if not app_row:
        raise APIError("Application not found", 404)
    if app_row.status not in ("accepted", "completed"):
        raise APIError("Only accepted volunteers can receive a shift payout", 400)
    if app_row.payout_status == "paid":
        raise APIError("Stipend has already been paid for this shift", 400)

    ev = app_row.event
    opp = app_row.opportunity
    amount = float(app_row.payout_amount or opp.stipend_amount or 0)

    # Match relevant budget category on the event based on shift role_category
    role_cat = (opp.role_category or "").lower()
    if "audio" in role_cat or "visual" in role_cat or "tech" in role_cat:
        cat_pattern = "%audio%"
    elif "hospitality" in role_cat or "catering" in role_cat:
        cat_pattern = "%catering%"
    elif "security" in role_cat or "safety" in role_cat:
        cat_pattern = "%security%"
    elif "logistic" in role_cat or "transport" in role_cat:
        cat_pattern = "%logistic%"
    else:
        cat_pattern = "%venue%"

    cat = (
        BudgetCategory.query.filter(
            BudgetCategory.event_id == ev.id,
            BudgetCategory.name.ilike(cat_pattern),
        ).first()
        or BudgetCategory.query.filter_by(event_id=ev.id).first()
    )

    expense = ActualExpense(
        event_id=ev.id,
        category_id=cat.id if cat else None,
        recorded_by=g.current_user.id,
        title=f"Volunteer Stipend: {app_row.applicant.full_name} — {opp.title}"[:180],
        amount=round(amount, 2),
        incurred_date=date.today(),
        vendor_name=f"Volunteer ({app_row.applicant.email})",
        notes=f"Automated payout for {opp.shift_hours}h shift ({opp.shift_date}).",
    )
    db.session.add(expense)
    db.session.flush()

    app_row.status = "completed"
    app_row.payout_status = "paid"
    app_row.payout_amount = round(amount, 2)
    app_row.expense_id = expense.id
    app_row.completed_at = app_row.completed_at or utcnow()
    app_row.paid_at = utcnow()

    evaluate_budget_alert(ev)
    notify_user(
        organization_id=opp.organization_id,
        user_id=app_row.user_id,
        notif_type="volunteer_stipend_paid",
        title=f"Stipend Paid: {opp.currency} {amount:,.2f}",
        message=f"Your stipend for '{opp.title}' ({ev.name}) has been approved and logged.",
        severity="info",
        event_id=ev.id,
        link="/my-shifts",
    )
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="volunteer_stipend_paid",
        entity_type="volunteer_application",
        entity_id=app_row.id,
        details={"amount": amount, "expense_id": expense.id},
    )
    db.session.commit()
    return jsonify({"application": app_row.to_dict(), "expense": expense.to_dict()}), 200
