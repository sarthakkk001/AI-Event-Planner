from app.extensions import db
from app.models.base import TimestampMixin


class VolunteerOpportunity(TimestampMixin, db.Model):
    __tablename__ = "volunteer_opportunities"
    __table_args__ = (
        db.Index("ix_vol_opp_event_status", "event_id", "status"),
        db.Index("ix_vol_opp_public_status", "is_public", "status"),
    )

    VALID_STATUSES = ("open", "filled", "closed", "cancelled")

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    organization_id = db.Column(
        db.Integer, db.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    title = db.Column(db.String(180), nullable=False)
    role_category = db.Column(db.String(80), nullable=False, default="Operations")
    description = db.Column(db.Text, nullable=True)
    skills_required = db.Column(db.String(255), nullable=True)

    shift_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(16), nullable=False, default="08:00")
    end_time = db.Column(db.String(16), nullable=False, default="17:00")
    shift_hours = db.Column(db.Float, nullable=False, default=8.0)

    slots_total = db.Column(db.Integer, nullable=False, default=1)
    stipend_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    currency = db.Column(db.String(10), nullable=False, default="USD")
    is_public = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(24), nullable=False, default="open")

    event = db.relationship("Event", backref=db.backref("volunteer_opportunities", cascade="all, delete-orphan"))
    organization = db.relationship("Organization")
    applications = db.relationship(
        "VolunteerApplication",
        back_populates="opportunity",
        cascade="all, delete-orphan",
        order_by="VolunteerApplication.created_at.desc()",
    )

    def to_dict(self, include_applications: bool = False) -> dict:
        filled_statuses = ("accepted", "completed")
        slots_filled = sum(1 for a in self.applications if a.status in filled_statuses)
        pending_apps = sum(1 for a in self.applications if a.status == "pending")
        stipend = float(self.stipend_amount or 0)

        data = {
            "id": self.id,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_location": self.event.location if self.event else None,
            "organization_id": self.organization_id,
            "organization_name": self.organization.name if self.organization else None,
            "title": self.title,
            "role_category": self.role_category,
            "description": self.description,
            "skills_required": self.skills_required,
            "shift_date": self.shift_date.isoformat() if self.shift_date else None,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "shift_hours": self.shift_hours,
            "slots_total": self.slots_total,
            "slots_filled": slots_filled,
            "slots_remaining": max(0, self.slots_total - slots_filled),
            "pending_applications": pending_apps,
            "stipend_amount": round(stipend, 2),
            "total_committed_stipend": round(stipend * slots_filled, 2),
            "currency": self.currency,
            "is_public": self.is_public,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_applications:
            data["applications"] = [a.to_dict() for a in self.applications]
        return data


class VolunteerApplication(TimestampMixin, db.Model):
    __tablename__ = "volunteer_applications"
    __table_args__ = (
        db.UniqueConstraint("opportunity_id", "user_id", name="uq_vol_app_opp_user"),
        db.Index("ix_vol_app_user", "user_id"),
        db.Index("ix_vol_app_event", "event_id"),
    )

    VALID_STATUSES = ("pending", "accepted", "rejected", "withdrawn", "completed")
    VALID_PAYOUT_STATUSES = ("unpaid", "pending_payout", "paid")

    id = db.Column(db.Integer, primary_key=True)
    opportunity_id = db.Column(
        db.Integer,
        db.ForeignKey("volunteer_opportunities.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    reviewed_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    expense_id = db.Column(
        db.Integer, db.ForeignKey("actual_expenses.id", ondelete="SET NULL"), nullable=True
    )

    applicant_pitch = db.Column(db.Text, nullable=True)
    skills = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(40), nullable=True)

    status = db.Column(db.String(24), nullable=False, default="pending")
    payout_status = db.Column(db.String(24), nullable=False, default="unpaid")
    payout_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)

    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    paid_at = db.Column(db.DateTime(timezone=True), nullable=True)

    opportunity = db.relationship("VolunteerOpportunity", back_populates="applications")
    event = db.relationship("Event")
    applicant = db.relationship("User", foreign_keys=[user_id])
    reviewer = db.relationship("User", foreign_keys=[reviewed_by])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "opportunity_id": self.opportunity_id,
            "opportunity_title": self.opportunity.title if self.opportunity else None,
            "role_category": self.opportunity.role_category if self.opportunity else None,
            "shift_date": (
                self.opportunity.shift_date.isoformat()
                if self.opportunity and self.opportunity.shift_date
                else None
            ),
            "start_time": self.opportunity.start_time if self.opportunity else None,
            "end_time": self.opportunity.end_time if self.opportunity else None,
            "shift_hours": self.opportunity.shift_hours if self.opportunity else None,
            "currency": self.opportunity.currency if self.opportunity else "USD",
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_location": self.event.location if self.event else None,
            "organization_name": (
                self.opportunity.organization.name
                if self.opportunity and self.opportunity.organization
                else None
            ),
            "user_id": self.user_id,
            "applicant_name": self.applicant.full_name if self.applicant else None,
            "applicant_email": self.applicant.email if self.applicant else None,
            "applicant_pitch": self.applicant_pitch,
            "skills": self.skills,
            "phone": self.phone,
            "status": self.status,
            "payout_status": self.payout_status,
            "payout_amount": float(self.payout_amount or 0),
            "expense_id": self.expense_id,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
