import hashlib
import re
import secrets
from datetime import timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token

from app.extensions import db, limiter
from app.models import Organization, OrganizationMember, User
from app.models.base import utcnow
from app.schemas import (
    ForgotPasswordSchema,
    LoginSchema,
    ProfileUpdateSchema,
    RegisterSchema,
    ResetPasswordSchema,
)
from app.services.audit_service import record_audit
from app.utils.auth_decorators import get_current_context, require_auth
from app.utils.errors import APIError

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    slug = base
    suffix = 1
    while Organization.query.filter_by(slug=slug).first() is not None:
        slug = f"{base}-{suffix}"
        suffix += 1
    return slug


def _build_auth_payload(user: User, membership: OrganizationMember | None) -> dict:
    memberships = OrganizationMember.query.filter_by(user_id=user.id, is_active=True).all()
    orgs = []
    for m in memberships:
        org_dict = m.organization.to_dict()
        org_dict["role"] = m.role
        orgs.append(org_dict)

    return {
        "user": user.to_dict(),
        "role": membership.role if membership else None,
        "organization": membership.organization.to_dict() if membership else None,
        "organizations": orgs,
    }


@auth_bp.post("/register")
@limiter.limit("20 per minute")
def register():
    data = RegisterSchema.model_validate(request.get_json(silent=True) or {})
    email = data.email.lower().strip()

    if User.query.filter_by(email=email).first():
        raise APIError("An account with this email already exists", 409)

    user = User(
        email=email,
        full_name=data.full_name.strip(),
        job_title=data.job_title,
        is_active=True,
    )
    user.set_password(data.password)
    db.session.add(user)
    db.session.flush()

    is_volunteer = data.account_type == "volunteer"
    org_name = (
        f"Volunteer · {data.full_name.strip()}"
        if is_volunteer
        else (data.organization_name or f"{data.full_name.strip()}'s Organization").strip()
    )
    assigned_role = "volunteer" if is_volunteer else "org_admin"

    org = Organization(
        name=org_name[:160],
        slug=_slugify(org_name),
        industry="Event Volunteer" if is_volunteer else (data.industry or "Corporate"),
        default_currency="USD",
    )
    db.session.add(org)
    db.session.flush()

    membership = OrganizationMember(
        organization_id=org.id,
        user_id=user.id,
        role=assigned_role,
        is_active=True,
    )
    db.session.add(membership)
    record_audit(
        organization_id=org.id,
        user_id=user.id,
        action="user_registered",
        entity_type="user",
        entity_id=user.id,
        details={"email": email, "role": assigned_role},
    )
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    payload = _build_auth_payload(user, membership)
    payload["access_token"] = token
    return jsonify(payload), 201


@auth_bp.post("/login")
@limiter.limit("30 per minute")
def login():
    data = LoginSchema.model_validate(request.get_json(silent=True) or {})
    user = User.query.filter_by(email=data.email.lower().strip()).first()
    if not user or not user.check_password(data.password):
        raise APIError("Invalid email or password", 401)
    if not user.is_active:
        raise APIError("Account is disabled", 403)

    membership = (
        OrganizationMember.query.filter_by(user_id=user.id, is_active=True)
        .order_by(OrganizationMember.id.asc())
        .first()
    )
    if membership:
        record_audit(
            organization_id=membership.organization_id,
            user_id=user.id,
            action="user_login",
            entity_type="user",
            entity_id=user.id,
        )
        db.session.commit()

    token = create_access_token(identity=str(user.id))
    payload = _build_auth_payload(user, membership)
    payload["access_token"] = token
    return jsonify(payload), 200


@auth_bp.get("/me")
@require_auth()
def me():
    user, membership = get_current_context()
    return jsonify(_build_auth_payload(user, membership)), 200


@auth_bp.put("/me")
@require_auth()
def update_me():
    user, membership = get_current_context()
    data = ProfileUpdateSchema.model_validate(request.get_json(silent=True) or {})
    if data.full_name is not None:
        user.full_name = data.full_name.strip()
    if data.job_title is not None:
        user.job_title = data.job_title.strip()
    if data.phone is not None:
        user.phone = data.phone.strip()

    record_audit(
        organization_id=membership.organization_id,
        user_id=user.id,
        action="profile_updated",
        entity_type="user",
        entity_id=user.id,
    )
    db.session.commit()
    return jsonify(_build_auth_payload(user, membership)), 200


@auth_bp.post("/logout")
@require_auth()
def logout():
    user, membership = get_current_context()
    record_audit(
        organization_id=membership.organization_id,
        user_id=user.id,
        action="user_logout",
        entity_type="user",
        entity_id=user.id,
    )
    db.session.commit()
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.post("/forgot-password")
@limiter.limit("10 per minute")
def forgot_password():
    data = ForgotPasswordSchema.model_validate(request.get_json(silent=True) or {})
    user = User.query.filter_by(email=data.email.lower().strip()).first()
    if user:
        raw_token = secrets.token_urlsafe(32)
        user.reset_token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        user.reset_token_expires_at = utcnow() + timedelta(minutes=30)
        db.session.commit()
    # Always return generic message to avoid user enumeration
    return (
        jsonify(
            {
                "message": "If an account exists for that email, a password reset link has been generated.",
            }
        ),
        200,
    )


@auth_bp.post("/reset-password")
@limiter.limit("10 per minute")
def reset_password():
    data = ResetPasswordSchema.model_validate(request.get_json(silent=True) or {})
    token_hash = hashlib.sha256(data.token.encode()).hexdigest()
    user = User.query.filter_by(reset_token_hash=token_hash).first()
    if not user or not user.reset_token_expires_at or user.reset_token_expires_at < utcnow():
        raise APIError("Invalid or expired password reset token", 400)

    user.set_password(data.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    db.session.commit()
    return jsonify({"message": "Password reset successfully"}), 200
