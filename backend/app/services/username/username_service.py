from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.user import User
from service_constants import MAX_BASE_LENGTH, MAX_USERNAME_LENGTH


def _slug(value: str) -> str:
    return "".join(character for character in value.lower() if character.isalnum())


def username_base(first_name: str | None, last_name: str | None, email: str) -> str:
    """Build a username base from the user's name, falling back to the email local part."""
    first = _slug(first_name or "")
    last = _slug(last_name or "")
    local = _slug(email.split("@", 1)[0])
    if first and last:
        base = f"{first}.{last}"
    else:
        base = first or last or local or "user"
    return base[:MAX_BASE_LENGTH]


def generate_username(
    db: Session,
    first_name: str | None,
    last_name: str | None,
    email: str,
) -> str:
    """Generate a unique username, appending a numeric suffix on collisions."""
    base = username_base(first_name, last_name, email)
    candidate = base
    suffix = 2
    while db.scalar(select(User.id).where(User.username == candidate)) is not None:
        candidate = f"{base}{suffix}"[:MAX_USERNAME_LENGTH]
        suffix += 1
    return candidate
