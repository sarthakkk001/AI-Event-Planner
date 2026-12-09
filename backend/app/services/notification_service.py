from datetime import date, timedelta
from app.extensions import db
from app.models import Event, Notification, OrganizationMember, Task


def notify_roles(
    organization_id: int,
    roles: tuple[str, ...],
    notif_type: str,
    title: str,
    message: str,
    severity: str = "info",
    event_id: int | None = None,
    link: str | None = None,
) -> None:
    members = OrganizationMember.query.filter(
        OrganizationMember.organization_id == organization_id,
        OrganizationMember.role.in_(roles),
        OrganizationMember.is_active.is_(True),
    ).all()
    for m in members:
        db.session.add(
            Notification(
                organization_id=organization_id,
                user_id=m.user_id,
                event_id=event_id,
                type=notif_type,
                severity=severity,
                title=title[:200],
                message=message,
                link=link,
            )
        )


def notify_user(
    organization_id: int,
    user_id: int,
    notif_type: str,
    title: str,
    message: str,
    severity: str = "info",
    event_id: int | None = None,
    link: str | None = None,
) -> None:
    db.session.add(
        Notification(
            organization_id=organization_id,
            user_id=user_id,
            event_id=event_id,
            type=notif_type,
            severity=severity,
            title=title[:200],
            message=message,
            link=link,
        )
    )


def evaluate_budget_alert(event: Event) -> None:
    total = float(event.total_budget or 0)
    if total <= 0:
        return
    spent = sum(float(e.amount or 0) for e in event.actual_expenses)
    pct = (spent / total) * 100
    if pct >= 100:
        notify_roles(
            organization_id=event.organization_id,
            roles=("org_admin", "event_manager"),
            notif_type="budget_overrun",
            title=f"Budget Exceeded: {event.name}",
            message=f"Actual expenses ({event.currency} {spent:,.2f}) exceeded total budget ({event.currency} {total:,.2f}).",
            severity="critical",
            event_id=event.id,
            link=f"/events/{event.id}",
        )
    elif pct >= 85:
        notify_roles(
            organization_id=event.organization_id,
            roles=("org_admin", "event_manager"),
            notif_type="budget_warning",
            title=f"Budget Warning ({pct:.0f}%): {event.name}",
            message=f"Budget utilization reached {pct:.1f}% ({event.currency} {spent:,.2f} / {total:,.2f}).",
            severity="warning",
            event_id=event.id,
            link=f"/events/{event.id}",
        )


def sync_smart_notifications(organization_id: int, user_id: int) -> None:
    """Ensure overdue tasks and imminent event reminders exist once without duplicating."""
    today = date.today()
    soon = today + timedelta(days=3)

    overdue_tasks = (
        Task.query.join(Event)
        .filter(
            Event.organization_id == organization_id,
            Task.status != "completed",
            Task.due_date.isnot(None),
            Task.due_date < today,
        )
        .limit(5)
        .all()
    )
    for task in overdue_tasks:
        title = f"Overdue Task: {task.title[:80]}"
        exists = Notification.query.filter_by(
            organization_id=organization_id, user_id=user_id, title=title, is_read=False
        ).first()
        if not exists:
            db.session.add(
                Notification(
                    organization_id=organization_id,
                    user_id=user_id,
                    event_id=task.event_id,
                    type="overdue_task",
                    severity="warning",
                    title=title,
                    message=f"Task was due on {task.due_date.isoformat()} for event #{task.event_id}.",
                    link=f"/events/{task.event_id}",
                )
            )

    upcoming_events = Event.query.filter(
        Event.organization_id == organization_id,
        Event.event_date >= today,
        Event.event_date <= soon,
        Event.status.notin_(("completed", "cancelled")),
    ).all()
    for ev in upcoming_events:
        title = f"Upcoming Event Reminder: {ev.name[:80]}"
        exists = Notification.query.filter_by(
            organization_id=organization_id, user_id=user_id, title=title, is_read=False
        ).first()
        if not exists:
            db.session.add(
                Notification(
                    organization_id=organization_id,
                    user_id=user_id,
                    event_id=ev.id,
                    type="event_reminder",
                    severity="info",
                    title=title,
                    message=f"{ev.name} is scheduled on {ev.event_date.isoformat()} at {ev.location}.",
                    link=f"/events/{ev.id}",
                )
            )
    db.session.commit()
