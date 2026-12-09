import re
from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Organization, OrganizationMember, User
from app.schemas import (
    MemberInviteSchema,
    MemberUpdateSchema,
    OrganizationCreateSchema,
    OrganizationUpdateSchema,
)
from app.services.audit_service import record_audit
from app.utils.auth_decorators import require_auth
from app.utils.errors import APIError

orgs_bp = Blueprint("organizations", __name__, url_prefix="/api/organizations")


def _unique_slug(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    slug = base
    idx = 1
    while Organization.query.filter_by(slug=slug).first() is not None:
        slug = f"{base}-{idx}"
        idx += 1
    return slug


@orgs_bp.get("")
@require_auth()
def list_organizations():
    memberships = OrganizationMember.query.filter_by(
        user_id=g.current_user.id, is_active=True
    ).all()
    items = []
    for m in memberships:
        d = m.organization.to_dict()
        d["role"] = m.role
        items.append(d)
    return jsonify({"organizations": items}), 200


@orgs_bp.post("")
@require_auth()
def create_organization():
    data = OrganizationCreateSchema.model_validate(request.get_json(silent=True) or {})
    org = Organization(
        name=data.name.strip(),
        slug=_unique_slug(data.name),
        industry=data.industry,
        description=data.description,
        default_currency=data.default_currency,
        timezone=data.timezone,
    )
    db.session.add(org)
    db.session.flush()

    db.session.add(
        OrganizationMember(
            organization_id=org.id,
            user_id=g.current_user.id,
            role="org_admin",
            is_active=True,
        )
    )
    record_audit(
        organization_id=org.id,
        user_id=g.current_user.id,
        action="organization_created",
        entity_type="organization",
        entity_id=org.id,
    )
    db.session.commit()
    res = org.to_dict()
    res["role"] = "org_admin"
    return jsonify({"organization": res}), 201


@orgs_bp.get("/<int:org_id>")
@require_auth()
def get_organization(org_id: int):
    membership = OrganizationMember.query.filter_by(
        organization_id=org_id, user_id=g.current_user.id, is_active=True
    ).first()
    if not membership:
        raise APIError("Access denied for this organization", 403)
    res = membership.organization.to_dict()
    res["role"] = membership.role
    return jsonify({"organization": res}), 200


@orgs_bp.put("/<int:org_id>")
@require_auth(("org_admin",))
def update_organization(org_id: int):
    if org_id != g.organization_id:
        raise APIError("Access denied for this organization", 403)

    org = Organization.query.get_or_404(org_id)
    data = OrganizationUpdateSchema.model_validate(request.get_json(silent=True) or {})
    for field in ("name", "industry", "description", "default_currency", "timezone", "notification_preferences"):
        val = getattr(data, field)
        if val is not None:
            setattr(org, field, val)

    record_audit(
        organization_id=org.id,
        user_id=g.current_user.id,
        action="organization_updated",
        entity_type="organization",
        entity_id=org.id,
    )
    db.session.commit()
    return jsonify({"organization": org.to_dict()}), 200


@orgs_bp.get("/<int:org_id>/members")
@require_auth()
def list_members(org_id: int):
    if org_id != g.organization_id:
        raise APIError("Access denied for this organization", 403)
    members = (
        OrganizationMember.query.filter_by(organization_id=org_id)
        .order_by(OrganizationMember.id.asc())
        .all()
    )
    return jsonify({"members": [m.to_dict() for m in members]}), 200


@orgs_bp.post("/<int:org_id>/members")
@require_auth(("org_admin",))
def invite_member(org_id: int):
    if org_id != g.organization_id:
        raise APIError("Access denied for this organization", 403)
    data = MemberInviteSchema.model_validate(request.get_json(silent=True) or {})
    email = data.email.lower().strip()

    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(
            email=email,
            full_name=data.full_name.strip(),
            job_title=data.job_title,
            is_active=True,
        )
        user.set_password(data.password or "Welcome123!")
        db.session.add(user)
        db.session.flush()

    existing = OrganizationMember.query.filter_by(
        organization_id=org_id, user_id=user.id
    ).first()
    if existing:
        existing.role = data.role
        existing.is_active = True
        member = existing
    else:
        member = OrganizationMember(
            organization_id=org_id,
            user_id=user.id,
            role=data.role,
            is_active=True,
        )
        db.session.add(member)

    record_audit(
        organization_id=org_id,
        user_id=g.current_user.id,
        action="member_added_or_updated",
        entity_type="organization_member",
        entity_id=user.id,
        details={"email": email, "role": data.role},
    )
    db.session.commit()
    return jsonify({"member": member.to_dict()}), 201


@orgs_bp.put("/<int:org_id>/members/<int:member_id>")
@require_auth(("org_admin",))
def update_member(org_id: int, member_id: int):
    if org_id != g.organization_id:
        raise APIError("Access denied for this organization", 403)
    member = OrganizationMember.query.filter_by(id=member_id, organization_id=org_id).first()
    if not member:
        raise APIError("Organization member not found", 404)

    data = MemberUpdateSchema.model_validate(request.get_json(silent=True) or {})
    if data.role is not None:
        member.role = data.role
    if data.is_active is not None:
        member.is_active = data.is_active

    record_audit(
        organization_id=org_id,
        user_id=g.current_user.id,
        action="member_role_updated",
        entity_type="organization_member",
        entity_id=member.id,
        details={"role": member.role, "is_active": member.is_active},
    )
    db.session.commit()
    return jsonify({"member": member.to_dict()}), 200


@orgs_bp.delete("/<int:org_id>/members/<int:member_id>")
@require_auth(("org_admin",))
def remove_member(org_id: int, member_id: int):
    if org_id != g.organization_id:
        raise APIError("Access denied for this organization", 403)
    member = OrganizationMember.query.filter_by(id=member_id, organization_id=org_id).first()
    if not member:
        raise APIError("Organization member not found", 404)
    if member.user_id == g.current_user.id:
        raise APIError("You cannot remove yourself from the organization", 400)

    db.session.delete(member)
    record_audit(
        organization_id=org_id,
        user_id=g.current_user.id,
        action="member_removed",
        entity_type="organization_member",
        entity_id=member_id,
    )
    db.session.commit()
    return jsonify({"message": "Member removed"}), 200
