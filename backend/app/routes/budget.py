from datetime import date
from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import ActualExpense, BudgetCategory, BudgetItem, Event
from app.schemas import BudgetCreateSchema, BudgetItemUpdateSchema
from app.services.audit_service import record_audit
from app.services.notification_service import evaluate_budget_alert
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError

budget_bp = Blueprint("budget", __name__, url_prefix="/api")


def _budget_summary_payload(ev: Event) -> dict:
    total_budget = float(ev.total_budget or 0)
    allocated = sum(float(c.allocated_amount or 0) for c in ev.budget_categories)
    estimated = sum(float(i.estimated_cost or 0) for i in ev.budget_items)
    actual_spent = sum(float(e.amount or 0) for e in ev.actual_expenses)
    utilization_pct = round((actual_spent / total_budget) * 100, 2) if total_budget > 0 else 0.0
    return {
        "currency": ev.currency,
        "total_budget": total_budget,
        "allocated_budget": round(allocated, 2),
        "estimated_total": round(estimated, 2),
        "actual_spent": round(actual_spent, 2),
        "remaining_budget": round(total_budget - actual_spent, 2),
        "utilization_pct": utilization_pct,
        "is_over_budget": actual_spent > total_budget and total_budget > 0,
        "categories": [c.to_dict() for c in ev.budget_categories],
        "items": [i.to_dict() for i in ev.budget_items],
        "actual_expenses": [e.to_dict() for e in ev.actual_expenses],
    }


@budget_bp.get("/events/<int:event_id>/budget")
@require_auth()
def get_event_budget(event_id: int):
    ev = Event.query.filter_by(id=event_id, organization_id=g.organization_id).first()
    if not ev:
        raise APIError("Event not found", 404)
    return jsonify({"budget": _budget_summary_payload(ev)}), 200


@budget_bp.post("/events/<int:event_id>/budget")
@require_auth(("org_admin", "event_manager"))
def create_budget_entry(event_id: int):
    ev = Event.query.filter_by(id=event_id, organization_id=g.organization_id).first()
    if not ev:
        raise APIError("Event not found", 404)

    data = BudgetCreateSchema.model_validate(request.get_json(silent=True) or {})

    if data.kind == "category":
        cat = BudgetCategory(
            event_id=ev.id,
            name=data.name.strip(),
            allocated_amount=round(float(data.allocated_amount or 0), 2),
            description=data.description,
            color=data.color or "#3B82F6",
        )
        db.session.add(cat)
        record_audit(
            organization_id=g.organization_id,
            user_id=g.current_user.id,
            event_id=ev.id,
            action="budget_category_created",
            entity_type="budget_category",
            details={"name": cat.name, "allocated": float(cat.allocated_amount)},
        )
        db.session.commit()
        return jsonify({"category": cat.to_dict(), "budget": _budget_summary_payload(ev)}), 201

    if data.kind == "expense":
        amount = float(data.amount if data.amount is not None else (data.estimated_cost or 0))
        expense = ActualExpense(
            event_id=ev.id,
            category_id=data.category_id,
            budget_item_id=data.budget_item_id,
            recorded_by=g.current_user.id,
            title=data.name.strip(),
            amount=round(amount, 2),
            incurred_date=data.incurred_date or date.today(),
            vendor_name=data.vendor_name,
            notes=data.description,
        )
        db.session.add(expense)
        db.session.flush()
        evaluate_budget_alert(ev)
        record_audit(
            organization_id=g.organization_id,
            user_id=g.current_user.id,
            event_id=ev.id,
            action="actual_expense_recorded",
            entity_type="actual_expense",
            entity_id=expense.id,
            details={"title": expense.title, "amount": float(expense.amount)},
        )
        db.session.commit()
        return jsonify({"expense": expense.to_dict(), "budget": _budget_summary_payload(ev)}), 201

    # Default: create budget line item
    cat = None
    if data.category_id:
        cat = BudgetCategory.query.filter_by(id=data.category_id, event_id=ev.id).first()
    if not cat:
        cat = BudgetCategory.query.filter_by(event_id=ev.id).first()
    if not cat:
        cat = BudgetCategory(
            event_id=ev.id,
            name="General Operations",
            allocated_amount=float(ev.total_budget or 0),
        )
        db.session.add(cat)
        db.session.flush()

    est = (
        float(data.estimated_cost)
        if data.estimated_cost is not None
        else round(data.quantity * data.unit_cost, 2)
    )
    item = BudgetItem(
        event_id=ev.id,
        category_id=cat.id,
        name=data.name.strip(),
        description=data.description,
        quantity=data.quantity,
        unit_cost=round(data.unit_cost, 2),
        estimated_cost=round(est, 2),
        cost_optimization_note=data.cost_optimization_note,
        status="planned",
    )
    db.session.add(item)
    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=ev.id,
        action="budget_item_created",
        entity_type="budget_item",
        details={"name": item.name, "estimated_cost": float(item.estimated_cost)},
    )
    db.session.commit()
    return jsonify({"item": item.to_dict(), "budget": _budget_summary_payload(ev)}), 201


@budget_bp.put("/budget-items/<int:item_id>")
@require_auth(("org_admin", "event_manager"))
def update_budget_item(item_id: int):
    item = (
        BudgetItem.query.join(Event)
        .filter(BudgetItem.id == item_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not item:
        raise APIError("Budget item not found", 404)

    data = BudgetItemUpdateSchema.model_validate(request.get_json(silent=True) or {})
    if data.name is not None:
        item.name = data.name.strip()
    if data.description is not None:
        item.description = data.description
    if data.quantity is not None:
        item.quantity = data.quantity
    if data.unit_cost is not None:
        item.unit_cost = round(data.unit_cost, 2)
    if data.estimated_cost is not None:
        item.estimated_cost = round(data.estimated_cost, 2)
    elif data.quantity is not None or data.unit_cost is not None:
        item.estimated_cost = round(float(item.quantity) * float(item.unit_cost), 2)
    if data.status is not None:
        item.status = data.status
    if data.cost_optimization_note is not None:
        item.cost_optimization_note = data.cost_optimization_note

    record_audit(
        organization_id=g.organization_id,
        user_id=g.current_user.id,
        event_id=item.event_id,
        action="budget_item_updated",
        entity_type="budget_item",
        entity_id=item.id,
        details={"estimated_cost": float(item.estimated_cost)},
    )
    db.session.commit()
    return jsonify({"item": item.to_dict(), "budget": _budget_summary_payload(item.event)}), 200


@budget_bp.delete("/budget-items/<int:item_id>")
@require_auth(("org_admin", "event_manager"))
def delete_budget_item(item_id: int):
    item = (
        BudgetItem.query.join(Event)
        .filter(BudgetItem.id == item_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not item:
        raise APIError("Budget item not found", 404)
    ev = item.event
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Budget item removed", "budget": _budget_summary_payload(ev)}), 200


@budget_bp.delete("/expenses/<int:expense_id>")
@require_auth(("org_admin", "event_manager"))
def delete_expense(expense_id: int):
    exp = (
        ActualExpense.query.join(Event)
        .filter(ActualExpense.id == expense_id, Event.organization_id == g.organization_id)
        .first()
    )
    if not exp:
        raise APIError("Expense not found", 404)
    ev = exp.event
    db.session.delete(exp)
    db.session.commit()
    return jsonify({"message": "Expense deleted", "budget": _budget_summary_payload(ev)}), 200
