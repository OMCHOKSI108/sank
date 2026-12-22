from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy.orm import Session

from app.core.security import password_context
from app.db.models.user import User
from app.schemas.user import LoginResponse
from app.services.auth.token_service import create_access_token, issue_auth_tokens
from app.services.role.role_service import get_or_create_role


def create_user(
    db: Session,
    *,
    email: str = "omchoksi99@gmail.com",
    username: str = "om.choksi",
    password: str = "Example-Pass-1!",
    role_name: str = "Developer",
    verified: bool = True,
    active: bool = True,
) -> User:
    role = get_or_create_role(db, role_name)
    user = User(
        email=email,
        username=username,
        hashed_password=password_context.hash(password),
        first_name="Om",
        last_name="Choksi",
        role_id=role.id,
        is_verified=verified,
        is_active=active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_header(user: User) -> dict[str, str]:
    token, _ = create_access_token(user)
    return {"Authorization": f"Bearer {token}"}


def create_session_tokens(db: Session, user: User) -> LoginResponse:
    tokens = issue_auth_tokens(db, user)
    db.commit()
    return tokens


def patch_forgot_email(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    sent: dict[str, object] = {}

    def fake_send(
        to_email: str,
        code: str,
        magic_url: str,
        expires_minutes: int,
    ) -> None:
        sent.update(
            to_email=to_email,
            code=code,
            magic_url=magic_url,
            expires_minutes=expires_minutes,
        )

    monkeypatch.setattr(
        "app.services.email.email_service.send_forgot_password_email",
        fake_send,
    )
    return sent


def patch_otp(monkeypatch: pytest.MonkeyPatch, code: str = "123456") -> None:
    monkeypatch.setattr(
        "app.services.otp.otp_policy.generate_otp",
        lambda: code,
    )


def extract_magic_token(magic_url: str) -> str:
    token = parse_qs(urlparse(magic_url).query).get("token")
    assert token
    return token[0]
