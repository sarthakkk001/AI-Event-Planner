from flask import Blueprint, g, jsonify, request
from app.extensions import limiter
from app.models import AIAgentRun, Event
from app.orchestration import TrioCoordinator
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.post("/plan")
@require_auth(("org_admin", "event_manager"))
@limiter.limit("15 per minute")
def run_ai_plan():
    body = request.get_json(silent=True) or {}
    event_id = body.get("event_id")
    if not event_id:
        raise APIError("event_id is required", 400)

    event = Event.query.filter_by(id=int(event_id), organization_id=g.organization_id).first()
    if not event:
        raise APIError("Event not found in your organization", 404)

    max_iters = body.get("max_iterations")
    coordinator = TrioCoordinator()
    run = coordinator.execute_for_event(
        event=event,
        triggered_by=g.current_user.id,
        max_iterations=max_iters,
    )
    return jsonify({"run": run.to_dict(include_reviews=True), "event": event.to_dict(include_details=True)}), 200


@ai_bp.get("/runs/<int:run_id>")
@require_auth()
def get_ai_run(run_id: int):
    run = (
        AIAgentRun.query.join(Event)
        .filter(AIAgentRun.id == run_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not run:
        raise APIError("AI run not found", 404)
    return jsonify({"run": run.to_dict(include_reviews=True)}), 200


@ai_bp.get("/runs/<int:run_id>/reviews")
@require_auth()
def get_ai_run_reviews(run_id: int):
    run = (
        AIAgentRun.query.join(Event)
        .filter(AIAgentRun.id == run_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not run:
        raise APIError("AI run not found", 404)
    return jsonify({"run_id": run.id, "reviews": [r.to_dict() for r in run.reviews]}), 200
