from app.extensions import db
from app.models.base import TimestampMixin


class BudgetCategory(TimestampMixin, db.Model):
    __tablename__ = "budget_categories"
    __table_args__ = (
        db.UniqueConstraint("event_id", "name", name="uq_budget_cat_event_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    name = db.Column(db.String(100), nullable=False)
    allocated_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    description = db.Column(db.Text, nullable=True)
    color = db.Column(db.String(20), nullable=False, default="#3B82F6")

    event = db.relationship("Event", back_populates="budget_categories")
    items = db.relationship(
        "BudgetItem", back_populates="category", cascade="all, delete-orphan"
    )
    expenses = db.relationship("ActualExpense", back_populates="category")

    def to_dict(self) -> dict:
        estimated = sum(float(i.estimated_cost or 0) for i in self.items)
        actual = sum(float(e.amount or 0) for e in self.expenses)
        allocated = float(self.allocated_amount or 0)
        return {
            "id": self.id,
            "event_id": self.event_id,
            "name": self.name,
            "allocated_amount": round(allocated, 2),
            "estimated_total": round(estimated, 2),
            "actual_spent": round(actual, 2),
            "variance": round(allocated - actual, 2),
            "over_budget": actual > allocated and allocated > 0,
            "description": self.description,
            "color": self.color,
        }


class BudgetItem(TimestampMixin, db.Model):
    __tablename__ = "budget_items"
    __table_args__ = (db.Index("ix_budget_items_event", "event_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    category_id = db.Column(
        db.Integer, db.ForeignKey("budget_categories.id", ondelete="CASCADE"), nullable=False
    )
    name = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=True)
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit_cost = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    estimated_cost = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    cost_optimization_note = db.Column(db.Text, nullable=True)
    alternative_suggestion = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(32), nullable=False, default="planned")

    event = db.relationship("Event", back_populates="budget_items")
    category = db.relationship("BudgetCategory", back_populates="items")
    expenses = db.relationship("ActualExpense", back_populates="budget_item")

    def to_dict(self) -> dict:
        actual = sum(float(e.amount or 0) for e in self.expenses)
        return {
            "id": self.id,
            "event_id": self.event_id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else None,
            "name": self.name,
            "description": self.description,
            "quantity": self.quantity,
            "unit_cost": float(self.unit_cost or 0),
            "estimated_cost": float(self.estimated_cost or 0),
            "actual_spent": round(actual, 2),
            "cost_optimization_note": self.cost_optimization_note,
            "alternative_suggestion": self.alternative_suggestion,
            "status": self.status,
        }


class ActualExpense(TimestampMixin, db.Model):
    __tablename__ = "actual_expenses"
    __table_args__ = (db.Index("ix_actual_expenses_event", "event_id"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    category_id = db.Column(
        db.Integer, db.ForeignKey("budget_categories.id", ondelete="SET NULL"), nullable=True
    )
    budget_item_id = db.Column(
        db.Integer, db.ForeignKey("budget_items.id", ondelete="SET NULL"), nullable=True
    )
    recorded_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    title = db.Column(db.String(180), nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    incurred_date = db.Column(db.Date, nullable=False)
    vendor_name = db.Column(db.String(160), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    event = db.relationship("Event", back_populates="actual_expenses")
    category = db.relationship("BudgetCategory", back_populates="expenses")
    budget_item = db.relationship("BudgetItem", back_populates="expenses")
    recorder = db.relationship("User", foreign_keys=[recorded_by])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else None,
            "budget_item_id": self.budget_item_id,
            "title": self.title,
            "amount": float(self.amount or 0),
            "incurred_date": self.incurred_date.isoformat() if self.incurred_date else None,
            "vendor_name": self.vendor_name,
            "notes": self.notes,
            "recorded_by": self.recorded_by,
            "recorded_by_name": self.recorder.full_name if self.recorder else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
