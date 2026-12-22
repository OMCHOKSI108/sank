from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models.role import Role
from service_constants import DEFAULT_ROLE_NAME, DEFAULT_ROLES


def slugify_role(name: str) -> str:
    cleaned = "".join(character.lower() if character.isalnum() else " " for character in name)
    return "-".join(cleaned.split()) or "role"


def get_or_create_role(db: Session, name: str | None) -> Role:
    role_name = (name or "").strip() or DEFAULT_ROLE_NAME
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is not None:
        return role
    base_slug = slugify_role(role_name)
    slug = base_slug
    suffix = 2
    while db.scalar(select(Role.id).where(Role.slug == slug)) is not None:
        slug = f"{base_slug}-{suffix}"
        suffix += 1
    default = next((item for item in DEFAULT_ROLES if item[0] == role_name), None)
    description = default[2] if default else None
    role = Role(name=role_name, slug=slug, description=description)
    db.add(role)
    db.flush()
    return role


def get_role_by_id(db: Session, role_id: UUID | None) -> Role | None:
    """Resolve a signup role by UUID, falling back to the default role only when omitted."""
    if role_id is None:
        return get_or_create_role(db, DEFAULT_ROLE_NAME)
    return db.get(Role, role_id)


def seed_default_roles(db: Session) -> list[Role]:
    """Ensure default roles exist with descriptions; safe to call on every boot."""
    roles: list[Role] = []
    changed = False
    for name, slug, description in DEFAULT_ROLES:
        role = db.scalar(select(Role).where(or_(Role.name == name, Role.slug == slug)))
        if role is None:
            role = Role(name=name, slug=slug, description=description)
            db.add(role)
            changed = True
        elif not role.description:
            role.description = description
            changed = True
        roles.append(role)
    if changed:
        db.commit()
    return roles
