from functools import wraps
from flask import g, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.models import OrganizationMember, User
from app.utils.errors import APIError


def get_current_context() -> tuple[User, OrganizationMember]:
    verify_jwt_in_request()
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user or not user.is_active:
        raise APIError("User account is inactive or does not exist", 401)

    requested_org_id = request.headers.get("X-Organization-Id") or request.args.get("organization_id")
    query = OrganizationMember.query.filter_by(user_id=user.id, is_active=True)
    if requested_org_id:
        try:
            org_id_int = int(requested_org_id)
        except ValueError:
            raise APIError("Invalid organization identifier", 400)
        membership = query.filter_by(organization_id=org_id_int).first()
        if not membership:
            raise APIError("Access denied for requested organization", 403)
    else:
        membership = query.order_by(OrganizationMember.id.asc()).first()
        if not membership:
            raise APIError("User does not belong to any active organization", 403)

    g.current_user = user
    g.current_membership = membership
    g.organization_id = membership.organization_id
    return user, membership


def require_auth(roles: tuple[str, ...] | None = None):
    """Enforce JWT auth, organization membership, and optional RBAC roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            _user, membership = get_current_context()
            if roles and membership.role not in roles:
                raise APIError(
                    f"Insufficient permissions. Required role: {', '.join(roles)}",
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
