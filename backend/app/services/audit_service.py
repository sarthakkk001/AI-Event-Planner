from flask import request
from app.extensions import db
from app.models import AuditLog


def record_audit(
    organization_id: int,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    user_id: int | None = None,
    event_id: int | None = None,
    details: dict | None = None,
) -> AuditLog:
    ip = None
    try:
        ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    except RuntimeError:
        ip = None

    entry = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        event_id=event_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
        ip_address=ip,
    )
    db.session.add(entry)
    return entry
