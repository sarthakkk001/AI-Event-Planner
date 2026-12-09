from datetime import date
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field


class RegisterSchema(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    job_title: str | None = Field(default=None, max_length=120)
    organization_name: str | None = Field(default=None, min_length=2, max_length=160)
    industry: str | None = Field(default="Corporate", max_length=100)
    account_type: Literal["organization", "volunteer"] = "organization"


class LoginSchema(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateSchema(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    job_title: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)


class ForgotPasswordSchema(BaseModel):
    email: EmailStr


class ResetPasswordSchema(BaseModel):
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=128)


class OrganizationCreateSchema(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    industry: str | None = Field(default="Corporate", max_length=100)
    description: str | None = None
    default_currency: str = Field(default="USD", max_length=10)
    timezone: str = Field(default="UTC", max_length=64)


class OrganizationUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    industry: str | None = Field(default=None, max_length=100)
    description: str | None = None
    default_currency: str | None = Field(default=None, max_length=10)
    timezone: str | None = Field(default=None, max_length=64)
    notification_preferences: dict[str, Any] | None = None


class MemberInviteSchema(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    role: Literal["org_admin", "event_manager", "team_member", "viewer"] = "team_member"
    job_title: str | None = Field(default=None, max_length=120)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class MemberUpdateSchema(BaseModel):
    role: Literal["org_admin", "event_manager", "team_member", "viewer"] | None = None
    is_active: bool | None = None


class EventRequirementsSchema(BaseModel):
    venue_requirements: str | None = ""
    catering_requirements: str | None = ""
    av_equipment: str | None = ""
    transportation: str | None = ""
    accommodation: str | None = ""
    security: str | None = ""
    decorations: str | None = ""
    marketing_promotions: str | None = ""
    custom_requirements: str | None = ""


class EventCreateSchema(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(default="Corporate", max_length=100)
    event_type: str = Field(default="Corporate", max_length=64)
    description: str | None = ""
    event_date: date
    start_time: str = Field(default="09:00", max_length=16)
    end_time: str = Field(default="17:00", max_length=16)
    location: str = Field(min_length=2, max_length=255)
    expected_guests: int = Field(ge=1, le=500000)
    total_budget: float = Field(ge=0)
    currency: str = Field(default="USD", max_length=10)
    budget_flexibility: str = Field(default="moderate", max_length=32)
    priority_mode: str = Field(default="Balanced", max_length=48)
    requirements: EventRequirementsSchema | None = None


class EventUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    category: str | None = Field(default=None, max_length=100)
    event_type: str | None = Field(default=None, max_length=64)
    description: str | None = None
    event_date: date | None = None
    start_time: str | None = Field(default=None, max_length=16)
    end_time: str | None = Field(default=None, max_length=16)
    location: str | None = Field(default=None, min_length=2, max_length=255)
    expected_guests: int | None = Field(default=None, ge=1, le=500000)
    total_budget: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, max_length=10)
    budget_flexibility: str | None = Field(default=None, max_length=32)
    priority_mode: str | None = Field(default=None, max_length=48)
    status: Literal[
        "draft",
        "ai_planning",
        "awaiting_approval",
        "approved",
        "in_progress",
        "completed",
        "cancelled",
    ] | None = None
    requirements: EventRequirementsSchema | None = None


class TaskCreateSchema(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    description: str | None = ""
    status: Literal["pending", "in_progress", "blocked", "completed"] = "pending"
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    due_date: date | None = None
    estimated_duration_minutes: int = Field(default=60, ge=5, le=10080)
    owner_role: str | None = Field(default="Team Member", max_length=100)
    is_milestone: bool = False
    assignee_ids: list[int] = Field(default_factory=list)


class TaskUpdateSchema(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=220)
    description: str | None = None
    status: Literal["pending", "in_progress", "blocked", "completed"] | None = None
    priority: Literal["low", "medium", "high", "critical"] | None = None
    due_date: date | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=5, le=10080)
    owner_role: str | None = Field(default=None, max_length=100)
    is_milestone: bool | None = None
    issue_reported: bool | None = None
    issue_note: str | None = None
    assignee_ids: list[int] | None = None


class BudgetCreateSchema(BaseModel):
    kind: Literal["category", "item", "expense"] = "item"
    category_id: int | None = None
    budget_item_id: int | None = None
    name: str = Field(min_length=2, max_length=180)
    description: str | None = ""
    allocated_amount: float | None = Field(default=None, ge=0)
    quantity: float = Field(default=1.0, gt=0)
    unit_cost: float = Field(default=0.0, ge=0)
    estimated_cost: float | None = Field(default=None, ge=0)
    amount: float | None = Field(default=None, ge=0)
    incurred_date: date | None = None
    vendor_name: str | None = Field(default=None, max_length=160)
    color: str | None = Field(default="#3B82F6", max_length=20)
    cost_optimization_note: str | None = None


class BudgetItemUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = None
    quantity: float | None = Field(default=None, gt=0)
    unit_cost: float | None = Field(default=None, ge=0)
    estimated_cost: float | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, max_length=32)
    cost_optimization_note: str | None = None


class ApprovalActionSchema(BaseModel):
    comment: str | None = Field(default="", max_length=2000)


class CommentCreateSchema(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    task_id: int | None = None
    is_issue_report: bool = False


class VolunteerOpportunityCreateSchema(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    role_category: str = Field(default="Operations", max_length=80)
    description: str | None = ""
    skills_required: str | None = Field(default="", max_length=255)
    shift_date: date | None = None
    start_time: str = Field(default="08:00", max_length=16)
    end_time: str = Field(default="17:00", max_length=16)
    shift_hours: float = Field(default=8.0, gt=0, le=24)
    slots_total: int = Field(default=1, ge=1, le=500)
    stipend_amount: float = Field(default=0.0, ge=0)
    currency: str | None = Field(default=None, max_length=10)
    is_public: bool = True


class VolunteerOpportunityUpdateSchema(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=180)
    role_category: str | None = Field(default=None, max_length=80)
    description: str | None = None
    skills_required: str | None = Field(default=None, max_length=255)
    slots_total: int | None = Field(default=None, ge=1, le=500)
    stipend_amount: float | None = Field(default=None, ge=0)
    is_public: bool | None = None
    status: Literal["open", "filled", "closed", "cancelled"] | None = None


class VolunteerApplySchema(BaseModel):
    applicant_pitch: str | None = Field(default="", max_length=1500)
    skills: str | None = Field(default="", max_length=255)
    phone: str | None = Field(default="", max_length=40)


class VolunteerReviewSchema(BaseModel):
    action: Literal["accept", "reject"]
