from uuid import UUID

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.models import Role, Permission, User
from app.schemas.schemas import RoleCreate


# ── Built-in permission names ──────────────────────────────────────────────────
DEFAULT_PERMISSIONS = [
    ("full_access", "Complete unrestricted access"),
    ("upload_document", "Upload financial documents"),
    ("edit_document", "Edit document metadata"),
    ("delete_document", "Delete documents"),
    ("view_document", "View document content"),
    ("review_document", "Review and annotate documents"),
    ("manage_roles", "Create and assign roles"),
    ("rag_index", "Trigger RAG indexing"),
    ("rag_search", "Perform semantic search"),
]

DEFAULT_ROLES = {
    "Admin": [
        "full_access", "upload_document", "edit_document",
        "delete_document", "view_document", "review_document",
        "manage_roles", "rag_index", "rag_search",
    ],
    "Financial Analyst": [
        "upload_document", "edit_document", "view_document",
        "rag_index", "rag_search",
    ],
    "Auditor": [
        "review_document", "view_document", "rag_search",
    ],
    "Client": [
        "view_document",
    ],
}


def seed_roles_and_permissions(db: Session) -> None:
    """Idempotent seeding of default permissions and roles."""
    for perm_name, perm_desc in DEFAULT_PERMISSIONS:
        if not db.query(Permission).filter(Permission.name == perm_name).first():
            db.add(Permission(name=perm_name, description=perm_desc))
    db.commit()

    for role_name, perm_names in DEFAULT_ROLES.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=f"Default {role_name} role")
            db.add(role)
            db.commit()
            db.refresh(role)
        perms = db.query(Permission).filter(Permission.name.in_(perm_names)).all()
        role.permissions = perms
        db.commit()


# ── Service functions ──────────────────────────────────────────────────────────

def create_role(db: Session, payload: RoleCreate) -> Role:
    if db.query(Role).filter(Role.name == payload.name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Role '{payload.name}' already exists",
        )
    role = Role(name=payload.name, description=payload.description)
    db.add(role)
    db.commit()
    db.refresh(role)

    if payload.permissions:
        perms = db.query(Permission).filter(Permission.name.in_(payload.permissions)).all()
        role.permissions = perms
        db.commit()

    return role


def assign_role_to_user(db: Session, user_id: UUID, role_name: str) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        raise HTTPException(status_code=404, detail=f"Role '{role_name}' not found")

    if role not in user.roles:
        user.roles.append(role)
        db.commit()
    return user


def get_user_roles(db: Session, user_id: UUID):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user.roles


def get_user_permissions(db: Session, user_id: UUID):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    perms = set()
    for role in user.roles:
        for perm in role.permissions:
            perms.add(perm.name)
    return list(perms)
