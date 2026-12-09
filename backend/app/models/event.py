from app.extensions import db
from app.models.base import JsonColumn, TimestampMixin


class Event(TimestampMixin, db.Model):
    __tablename__ = "events"
    __table_args__ = (
        db.Index("ix_events_org_status", "organization_id", "status"),
        db.Index("ix_events_org_date", "organization_id", "event_date"),
    )

    VALID_STATUSES = (
        "draft",
        "ai_planning",
        "awaiting_approval",
        "approved",
        "in_progress",
        "completed",
        "cancelled",
    )

    VALID_TYPES = (
        "Corporate",
        "Conference",
        "College Fest",
        "Workshop",
        "Seminar",
        "Birthday",
        "Product Launch",
        "Annual Meeting",
        "Custom",
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(
        db.Integer, db.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False, default="Operations")
    event_type = db.Column(db.String(64), nullable=False, default="Corporate")
    description = db.Column(db.Text, nullable=True)

    event_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(16), nullable=False, default="09:00")
    end_time = db.Column(db.String(16), nullable=False, default="18:00")
    location = db.Column(db.String(255), nullable=False)
    expected_guests = db.Column(db.Integer, nullable=False, default=100)

    total_budget = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    currency = db.Column(db.String(10), nullable=False, default="USD")
    budget_flexibility = db.Column(db.String(32), nullable=False, default="moderate")
    priority_mode = db.Column(db.String(48), nullable=False, default="Balanced")

    status = db.Column(db.String(32), nullable=False, default="draft")
    risk_level = db.Column(db.String(24), nullable=False, default="low")
    ai_verification_status = db.Column(db.String(40), nullable=False, default="not_run")
    completion_percentage = db.Column(db.Float, nullable=False, default=0.0)
    latest_ai_run_id = db.Column(db.Integer, nullable=True)

    organization = db.relationship("Organization", back_populates="events")
    creator = db.relationship("User", foreign_keys=[created_by])
    requirements = db.relationship(
        "EventRequirement",
        back_populates="event",
        uselist=False,
        cascade="all, delete-orphan",
    )
    schedules = db.relationship(
        "Schedule", back_populates="event", cascade="all, delete-orphan", order_by="Schedule.sort_order"
    )
    tasks = db.relationship(
        "Task", back_populates="event", cascade="all, delete-orphan"
    )
    budget_categories = db.relationship(
        "BudgetCategory", back_populates="event", cascade="all, delete-orphan"
    )
    budget_items = db.relationship(
        "BudgetItem", back_populates="event", cascade="all, delete-orphan"
    )
    actual_expenses = db.relationship(
        "ActualExpense", back_populates="event", cascade="all, delete-orphan"
    )
    ai_runs = db.relationship(
        "AIAgentRun", back_populates="event", cascade="all, delete-orphan"
    )
    risks = db.relationship(
        "RiskAssessment", back_populates="event", cascade="all, delete-orphan"
    )
    approvals = db.relationship(
        "Approval", back_populates="event", cascade="all, delete-orphan"
    )
    resources = db.relationship(
        "Resource", back_populates="event", cascade="all, delete-orphan"
    )
    vendors = db.relationship(
        "Vendor", back_populates="event", cascade="all, delete-orphan"
    )

    def to_dict(self, include_details: bool = False) -> dict:
        allocated = sum(float(c.allocated_amount or 0) for c in self.budget_categories)
        actual_spent = sum(float(e.amount or 0) for e in self.actual_expenses)
        total_budget = float(self.total_budget or 0)
        utilization_pct = round((actual_spent / total_budget * 100), 2) if total_budget > 0 else 0.0

        data = {
            "id": self.id,
            "organization_id": self.organization_id,
            "created_by": self.created_by,
            "name": self.name,
            "category": self.category,
            "event_type": self.event_type,
            "description": self.description,
            "event_date": self.event_date.isoformat() if self.event_date else None,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "location": self.location,
            "expected_guests": self.expected_guests,
            "total_budget": total_budget,
            "allocated_budget": round(allocated, 2),
            "actual_spent": round(actual_spent, 2),
            "budget_utilization_pct": utilization_pct,
            "currency": self.currency,
            "budget_flexibility": self.budget_flexibility,
            "priority_mode": self.priority_mode,
            "status": self.status,
            "risk_level": self.risk_level,
            "ai_verification_status": self.ai_verification_status,
            "completion_percentage": round(float(self.completion_percentage or 0), 1),
            "latest_ai_run_id": self.latest_ai_run_id,
            "task_count": len(self.tasks),
            "completed_task_count": sum(1 for t in self.tasks if t.status == "completed"),
            "open_risk_count": sum(1 for r in self.risks if r.status == "open"),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_details:
            data["requirements"] = self.requirements.to_dict() if self.requirements else None
        return data


class EventRequirement(TimestampMixin, db.Model):
    __tablename__ = "event_requirements"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    venue_requirements = db.Column(db.Text, nullable=True)
    catering_requirements = db.Column(db.Text, nullable=True)
    av_equipment = db.Column(db.Text, nullable=True)
    transportation = db.Column(db.Text, nullable=True)
    accommodation = db.Column(db.Text, nullable=True)
    security = db.Column(db.Text, nullable=True)
    decorations = db.Column(db.Text, nullable=True)
    marketing_promotions = db.Column(db.Text, nullable=True)
    custom_requirements = db.Column(db.Text, nullable=True)

    event = db.relationship("Event", back_populates="requirements")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "venue_requirements": self.venue_requirements or "",
            "catering_requirements": self.catering_requirements or "",
            "av_equipment": self.av_equipment or "",
            "transportation": self.transportation or "",
            "accommodation": self.accommodation or "",
            "security": self.security or "",
            "decorations": self.decorations or "",
            "marketing_promotions": self.marketing_promotions or "",
            "custom_requirements": self.custom_requirements or "",
        }


class Schedule(TimestampMixin, db.Model):
    __tablename__ = "schedules"
    __table_args__ = (db.Index("ix_schedules_event_order", "event_id", "sort_order"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    start_time = db.Column(db.String(32), nullable=False)
    end_time = db.Column(db.String(32), nullable=False)
    phase = db.Column(db.String(80), nullable=False, default="Execution")
    owner_role = db.Column(db.String(100), nullable=True)
    assigned_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_milestone = db.Column(db.Boolean, nullable=False, default=False)
    dependencies = db.Column(JsonColumn, nullable=False, default=list)
    conflict_flag = db.Column(db.Boolean, nullable=False, default=False)
    conflict_note = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)

    event = db.relationship("Event", back_populates="schedules")
    assigned_user = db.relationship("User", foreign_keys=[assigned_user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "title": self.title,
            "description": self.description,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "phase": self.phase,
            "owner_role": self.owner_role,
            "assigned_user_id": self.assigned_user_id,
            "assigned_user_name": self.assigned_user.full_name if self.assigned_user else None,
            "is_milestone": self.is_milestone,
            "dependencies": self.dependencies or [],
            "conflict_flag": self.conflict_flag,
            "conflict_note": self.conflict_note,
            "sort_order": self.sort_order,
        }


class Task(TimestampMixin, db.Model):
    __tablename__ = "tasks"
    __table_args__ = (
        db.Index("ix_tasks_event_status", "event_id", "status"),
        db.Index("ix_tasks_due_date", "due_date"),
    )

    VALID_STATUSES = ("pending", "in_progress", "blocked", "completed")
    VALID_PRIORITIES = ("low", "medium", "high", "critical")

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    schedule_id = db.Column(
        db.Integer, db.ForeignKey("schedules.id", ondelete="SET NULL"), nullable=True
    )
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    title = db.Column(db.String(220), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(32), nullable=False, default="pending")
    priority = db.Column(db.String(24), nullable=False, default="medium")
    due_date = db.Column(db.Date, nullable=True)
    estimated_duration_minutes = db.Column(db.Integer, nullable=False, default=60)
    owner_role = db.Column(db.String(100), nullable=True)
    dependencies = db.Column(JsonColumn, nullable=False, default=list)
    is_milestone = db.Column(db.Boolean, nullable=False, default=False)
    issue_reported = db.Column(db.Boolean, nullable=False, default=False)
    issue_note = db.Column(db.Text, nullable=True)

    event = db.relationship("Event", back_populates="tasks")
    assignments = db.relationship(
        "TaskAssignment", back_populates="task", cascade="all, delete-orphan"
    )
    comments = db.relationship(
        "Comment", back_populates="task", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "schedule_id": self.schedule_id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "estimated_duration_minutes": self.estimated_duration_minutes,
            "owner_role": self.owner_role,
            "dependencies": self.dependencies or [],
            "is_milestone": self.is_milestone,
            "issue_reported": self.issue_reported,
            "issue_note": self.issue_note,
            "assignees": [a.to_dict() for a in self.assignments],
            "comments_count": len(self.comments),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class TaskAssignment(TimestampMixin, db.Model):
    __tablename__ = "task_assignments"
    __table_args__ = (
        db.UniqueConstraint("task_id", "user_id", name="uq_task_user"),
        db.Index("ix_task_assignments_user", "user_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(
        db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    assigned_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    role_note = db.Column(db.String(100), nullable=True)

    task = db.relationship("Task", back_populates="assignments")
    user = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else None,
            "user_email": self.user.email if self.user else None,
            "role_note": self.role_note,
        }
