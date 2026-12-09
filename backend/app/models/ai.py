from app.extensions import db
from app.models.base import JsonColumn, TimestampMixin, utcnow


class AIAgentRun(TimestampMixin, db.Model):
    __tablename__ = "ai_agent_runs"
    __table_args__ = (db.Index("ix_ai_runs_event", "event_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    triggered_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status = db.Column(db.String(40), nullable=False, default="running")
    provider_mode = db.Column(db.String(40), nullable=False, default="deterministic_fallback")
    model_name = db.Column(db.String(100), nullable=True)
    max_iterations = db.Column(db.Integer, nullable=False, default=3)
    iterations_used = db.Column(db.Integer, nullable=False, default=0)
    final_verdict = db.Column(db.String(40), nullable=False, default="pending")
    summary = db.Column(db.Text, nullable=True)
    mastermind_output = db.Column(JsonColumn, nullable=True)
    workhorse_output = db.Column(JsonColumn, nullable=True)
    total_duration_ms = db.Column(db.Integer, nullable=False, default=0)
    error_message = db.Column(db.Text, nullable=True)
    started_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    event = db.relationship("Event", back_populates="ai_runs")
    reviews = db.relationship(
        "AIAgentReview",
        back_populates="ai_run",
        cascade="all, delete-orphan",
        order_by="AIAgentReview.iteration_number, AIAgentReview.id",
    )
    risks = db.relationship(
        "RiskAssessment", back_populates="ai_run", cascade="all, delete-orphan"
    )

    def to_dict(self, include_reviews: bool = True) -> dict:
        data = {
            "id": self.id,
            "event_id": self.event_id,
            "triggered_by": self.triggered_by,
            "status": self.status,
            "provider_mode": self.provider_mode,
            "model_name": self.model_name,
            "max_iterations": self.max_iterations,
            "iterations_used": self.iterations_used,
            "final_verdict": self.final_verdict,
            "summary": self.summary,
            "mastermind_output": self.mastermind_output,
            "workhorse_output": self.workhorse_output,
            "total_duration_ms": self.total_duration_ms,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
        if include_reviews:
            data["reviews"] = [r.to_dict() for r in self.reviews]
        return data


class AIAgentReview(TimestampMixin, db.Model):
    __tablename__ = "ai_agent_reviews"
    __table_args__ = (db.Index("ix_ai_reviews_run", "ai_run_id"),)

    id = db.Column(db.Integer, primary_key=True)
    ai_run_id = db.Column(
        db.Integer, db.ForeignKey("ai_agent_runs.id", ondelete="CASCADE"), nullable=False
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    iteration_number = db.Column(db.Integer, nullable=False, default=1)
    agent_name = db.Column(db.String(40), nullable=False)  # mastermind | workhorse | devils_advocate
    target_agent = db.Column(db.String(40), nullable=True)
    status = db.Column(db.String(40), nullable=False, default="completed")
    decision = db.Column(db.String(40), nullable=True)  # approved | revision_requested | completed
    payload = db.Column(JsonColumn, nullable=True)
    summary = db.Column(db.Text, nullable=True)
    duration_ms = db.Column(db.Integer, nullable=False, default=0)

    ai_run = db.relationship("AIAgentRun", back_populates="reviews")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ai_run_id": self.ai_run_id,
            "event_id": self.event_id,
            "iteration_number": self.iteration_number,
            "agent_name": self.agent_name,
            "target_agent": self.target_agent,
            "status": self.status,
            "decision": self.decision,
            "payload": self.payload,
            "summary": self.summary,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class RiskAssessment(TimestampMixin, db.Model):
    __tablename__ = "risk_assessments"
    __table_args__ = (db.Index("ix_risks_event_sev", "event_id", "severity"),)

    VALID_SEVERITIES = ("low", "medium", "high", "critical")
    VALID_STATUSES = ("open", "mitigated", "accepted", "resolved")

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    ai_run_id = db.Column(
        db.Integer, db.ForeignKey("ai_agent_runs.id", ondelete="CASCADE"), nullable=True
    )
    iteration_number = db.Column(db.Integer, nullable=False, default=1)
    title = db.Column(db.String(220), nullable=False)
    category = db.Column(db.String(64), nullable=False, default="operational")
    severity = db.Column(db.String(24), nullable=False, default="medium")
    description = db.Column(db.Text, nullable=False)
    affected_items = db.Column(JsonColumn, nullable=False, default=list)
    recommended_correction = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(32), nullable=False, default="open")
    resolved_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    event = db.relationship("Event", back_populates="risks")
    ai_run = db.relationship("AIAgentRun", back_populates="risks")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "ai_run_id": self.ai_run_id,
            "iteration_number": self.iteration_number,
            "title": self.title,
            "category": self.category,
            "severity": self.severity,
            "description": self.description,
            "affected_items": self.affected_items or [],
            "recommended_correction": self.recommended_correction,
            "status": self.status,
            "resolved_by": self.resolved_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
