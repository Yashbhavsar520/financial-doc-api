from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import require_permission
from app.schemas.schemas import RoleCreate, RoleOut, AssignRoleRequest
from app.services.role_service import (
    create_role,
    assign_role_to_user,
    get_user_roles,
    get_user_permissions,
)

router = APIRouter(tags=["Roles & Permissions"])


@router.post("/roles/create", response_model=RoleOut, status_code=201)
def create_new_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("manage_roles")),
):
    """Create a new role (Admin only)."""
    role = create_role(db, payload)
    return RoleOut(
        id=role.id,
        name=role.name,
        description=role.description,
        permissions=[p.name for p in role.permissions],
        created_at=role.created_at,
    )


@router.post("/users/assign-role")
def assign_role(
    payload: AssignRoleRequest,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("manage_roles")),
):
    """Assign a role to a user."""
    assign_role_to_user(db, payload.user_id, payload.role_name)
    return {"message": f"Role '{payload.role_name}' assigned to user {payload.user_id}"}


@router.get("/users/{user_id}/roles")
def user_roles(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("manage_roles")),
):
    """Retrieve roles assigned to a specific user."""
    roles = get_user_roles(db, user_id)
    return {"user_id": str(user_id), "roles": [r.name for r in roles]}


@router.get("/users/{user_id}/permissions")
def user_permissions(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("manage_roles")),
):
    """View all permissions a user has (derived from their roles)."""
    perms = get_user_permissions(db, user_id)
    return {"user_id": str(user_id), "permissions": perms}
