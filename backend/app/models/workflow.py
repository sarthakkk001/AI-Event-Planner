from app.extensions import db
from app.models.base import JsonColumn, TimestampMixin


class Approval(TimestampMixin, db.Model):
    __tablename__ = "approvals"
    __table_args__ = (db.Index("ix_approvals_event", "event_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    submitted_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action = db.Column(db.String(40), nullable=False)  # submitted | approved | revision_requested
    comment = db.Column(db.Text, nullable=True)
    status_before = db.Column(db.String(40), nullable=False)
    status_after = db.Column(db.String(40), nullable=False)

    event = db.relationship("Event", back_populates="approvals")
    submitter = db.relationship("User", foreign_keys=[submitted_by])
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "submitted_by": self.submitted_by,
            "submitter_name": self.submitter.full_name if self.submitter else None,
            "reviewer_id": self.reviewer_id,
            "reviewer_name": self.reviewer.full_name if self.reviewer else None,
            "action": self.action,
            "comment": self.comment,
            "status_before": self.status_before,
            "status_after": self.status_after,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"
    __table_args__ = (
        db.Index("ix_notifications_org_user_read", "organization_id", "user_id", "is_read"),
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(
        db.Integer, db.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=True
    )
    type = db.Column(db.String(48), nullable=False)
    severity = db.Column(db.String(24), nullable=False, default="info")
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    link = db.Column(db.String(255), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "organization_id": self.organization_id,
            "user_id": self.user_id,
            "event_id": self.event_id,
            "type": self.type,
            "severity": self.severity,
            "title": self.title,
            "message": self.message,
            "is_read": self.is_read,
            "link": self.link,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Comment(TimestampMixin, db.Model):
    __tablename__ = "comments"
    __table_args__ = (db.Index("ix_comments_event_task", "event_id", "task_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    task_id = db.Column(
        db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    content = db.Column(db.Text, nullable=False)
    is_issue_report = db.Column(db.Boolean, nullable=False, default=False)

    task = db.relationship("Task", back_populates="comments")
    author = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "task_id": self.task_id,
            "user_id": self.user_id,
            "author_name": self.author.full_name if self.author else "System",
            "author_email": self.author.email if self.author else None,
            "content": self.content,
            "is_issue_report": self.is_issue_report,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AuditLog(TimestampMixin, db.Model):
    __tablename__ = "audit_logs"
    __table_args__ = (db.Index("ix_audit_org_created", "organization_id", "created_at"),)

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(
        db.Integer, db.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(64), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(JsonColumn, nullable=False, default=dict)
    ip_address = db.Column(db.String(64), nullable=True)

    actor = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "organization_id": self.organization_id,
            "user_id": self.user_id,
            "actor_name": self.actor.full_name if self.actor else "System",
            "event_id": self.event_id,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": self.details or {},
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Resource(TimestampMixin, db.Model):
    __tablename__ = "resources"
    __table_args__ = (db.Index("ix_resources_event", "event_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    name = db.Column(db.String(180), nullable=False)
    resource_type = db.Column(db.String(64), nullable=False, default="Equipment")
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit = db.Column(db.String(32), nullable=False, default="units")
    status = db.Column(db.String(32), nullable=False, default="needed")
    assigned_to_role = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    event = db.relationship("Event", back_populates="resources")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "name": self.name,
            "resource_type": self.resource_type,
            "quantity": self.quantity,
            "unit": self.unit,
            "status": self.status,
            "assigned_to_role": self.assigned_to_role,
            "notes": self.notes,
        }


class Vendor(TimestampMixin, db.Model):
    __tablename__ = "vendors"
    __table_args__ = (db.Index("ix_vendors_event", "event_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    name = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Services")
    requirement_summary = db.Column(db.Text, nullable=True)
    estimated_cost = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    status = db.Column(db.String(32), nullable=False, default="identified")
    contact_info = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    event = db.relationship("Event", back_populates="vendors")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "name": self.name,
            "category": self.category,
            "requirement_summary": self.requirement_summary,
            "estimated_cost": float(self.estimated_cost or 0),
            "status": self.status,
            "contact_info": self.contact_info,
            "notes": self.notes,
        }
