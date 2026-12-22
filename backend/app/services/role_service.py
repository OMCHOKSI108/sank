from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.role import Role

DEFAULT_ROLE_NAME = "Super Admin"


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
    role = Role(name=role_name, slug=slug)
    db.add(role)
    db.flush()
    return role
