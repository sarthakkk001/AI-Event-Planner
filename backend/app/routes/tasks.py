from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Event, OrganizationMember, Task, TaskAssignment
from app.schemas import TaskCreateSchema, TaskUpdateSchema
from app.services.audit_service import record_audit
from app.services.notification_service import notify_roles, notify_user
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError

tasks_bp = Blueprint("tasks", __name__, url_prefix="/api")


def _recompute_event_completion(event: Event) -> None:
    total = Task.query.filter_by(event_id=event.id).count()
    if total == 0:
        event.completion_percentage = 0.0
        return
    done = Task.query.filter_by(event_id=event.id, status="completed").count()
    event.completion_percentage = round((done / total) * 100.0, 1)


@tasks_bp.get("/tasks/my")
@require_auth()
def my_tasks():
    tasks = (
        Task.query.join(Event)
        .join(TaskAssignment)
        .filter(
            Event.organization_id == g.organization_id,
            TaskAssignment.user_id == g.current_user.id,
        )
        .order_by(Task.due_date.asc().nullslast(), Task.id.desc())
        .all()
    )
    results = []
    for t in tasks:
        d = t.to_dict()
        d["event_name"] = t.event.name
        results.append(d)
    return jsonify({"tasks": results}), 200


@tasks_bp.get("/events/<int:event_id>/tasks")
@require_auth()
def list_event_tasks(event_id: int):
    ev = Event.query.filter_by(id=event_id, organization_id=g.organization_id).first()
    if not ev:
        raise APIError("Event not found", 404)

    query = Task.query.filter_by(event_id=ev.id)
    status_filter = request.args.get("status")
    if status_filter:
        query = query.filter(Task.status == status_filter)
    priority_filter = request.args.get("priority")
    if priority_filter:
        query = query.filter(Task.priority == priority_filter)

    tasks = query.order_by(Task.due_date.asc().nullslast(), Task.id.asc()).all()
    return jsonify({"tasks": [t.to_dict() for t in tasks]}), 200


@tasks_bp.post("/events/<int:event_id>/tasks")
@require_auth(("org_admin", "event_manager"))
def create_task(event_id: int):
    ev = Event.query.filter_by(id=event_id, organization_id=g.organization_id).first()
    if not ev:
        raise APIError("Event not found", 404)

    data = TaskCreateSchema.model_validate(request.get_json(silent=True) or {})
    task = Task(
        event_id=ev.id,
        created_by=g.current_user.id,
        title=data.title.strip(),
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_date=data.due_date,
        estimated_duration_minutes=data.estimated_duration_minutes,
        owner_role=data.owner_role,
        is_milestone=data.is_milestone,
    )
    db.session.add(task)
    db.session.flush()

    for uid in data.assignee_ids:
        member = OrganizationMember.query.filter_by(
            organization_id=g.organization_id, user_id=uid, is_active=True
        ).first()
        if member:
            db.session.add(
                TaskAssignment(task_id=task.id, user_id=uid, assigned_by=g.current_user.id)
            )
            notify_user(
                organization_id=g.organization_id,
                user_id=uid,
                notif_type="task_assigned",
                title=f"New Task Assigned: {task.title[:80]}",
                message=f"You were assigned to '{task.title}' on {ev.name}.",
                severity="info",
                event_id=ev.id,
                link=f"/events/{ev.id}",
            )

    _recompute_event_completion(ev)
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="task_created",
        entity_type="task",
        entity_id=task.id,
        details={"title": task.title},
    )
    db.session.commit()
    return jsonify({"task": task.to_dict()}), 201


@tasks_bp.put("/tasks/<int:task_id>")
@require_auth(("org_admin", "event_manager", "team_member"))
def update_task(task_id: int):
    task = (
        Task.query.join(Event)
        .filter(Task.id == task_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not task:
        raise APIError("Task not found", 404)

    data = TaskUpdateSchema.model_validate(request.get_json(silent=True) or {})
    role = g.current_membership.role

    # Team members can update status and report issues; managers/admins can edit all fields
    if role == "team_member":
        if data.status is not None:
            task.status = data.status
        if data.issue_reported is not None:
            task.issue_reported = data.issue_reported
        if data.issue_note is not None:
            task.issue_note = data.issue_note
    else:
        for field in (
            "title",
            "description",
            "status",
            "priority",
            "due_date",
            "estimated_duration_minutes",
            "owner_role",
            "is_milestone",
            "issue_reported",
            "issue_note",
        ):
            val = getattr(data, field)
            if val is not None:
                setattr(task, field, val)

        if data.assignee_ids is not None:
            TaskAssignment.query.filter_by(task_id=task.id).delete()
            for uid in data.assignee_ids:
                member = OrganizationMember.query.filter_by(
                    organization_id=g.organization_id, user_id=uid, is_active=True
                ).first()
                if member:
                    db.session.add(
                        TaskAssignment(
                            task_id=task.id, user_id=uid, assigned_by=g.current_user.id
                        )
                    )

    if data.issue_reported:
        notify_roles(
            organization_id=g.organization_id,
            roles=("org_admin", "event_manager"),
            notif_type="task_issue_reported",
            title=f"Task Issue Flagged: {task.title[:80]}",
            message=f"{g.current_user.full_name} reported an issue: {task.issue_note or 'Check task details'}",
            severity="warning",
            event_id=task.event_id,
            link=f"/events/{task.event_id}",
        )

    _recompute_event_completion(task.event)
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=task.event_id,
        action="task_updated",
        entity_type="task",
        entity_id=task.id,
        details={"status": task.status, "issue_reported": task.issue_reported},
    )
    db.session.commit()
    return jsonify({"task": task.to_dict(), "event_completion_pct": task.event.completion_percentage}), 200


@tasks_bp.delete("/tasks/<int:task_id>")
@require_auth(("org_admin", "event_manager"))
def delete_task(task_id: int):
    task = (
        Task.query.join(Event)
        .filter(Task.id == task_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not task:
        raise APIError("Task not found", 404)

    ev = task.event
    db.session.delete(task)
    db.session.flush()
    _recompute_event_completion(ev)
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="task_deleted",
        entity_type="task",
        entity_id=task_id,
    )
    db.session.commit()
    return jsonify({"message": "Task deleted", "event_completion_pct": ev.completion_percentage}), 200
