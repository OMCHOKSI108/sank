from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models.user import User
from app.services.auth import action_tokens
from service_constants import OTP_WINDOW
from tests.helpers import (
    auth_header,
    create_user,
    extract_magic_token,
    patch_forgot_email,
    patch_otp,
)


def _request_magic_link(
    client: TestClient,
    db: Session,
    payloads: dict[str, dict[str, object]],
    monkeypatch,
) -> tuple[User, dict[str, object]]:
    user = create_user(db)
    sent = patch_forgot_email(monkeypatch)
    patch_otp(monkeypatch)
    response = client.post(
        "/auth/forgot-password",
        json=payloads["forgot_password"],
        headers=auth_header(user),
    )
    assert response.status_code == 200
    return user, sent


def test_magic_login_works_once_and_invalidates_otp(
    client: TestClient,
    db: Session,
    payloads: dict[str, dict[str, object]],
    monkeypatch,
) -> None:
    user, sent = _request_magic_link(client, db, payloads, monkeypatch)
    token = extract_magic_token(str(sent["magic_url"]))

    response = client.post("/auth/magic-login", json={"token": token})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == user.email
    db.refresh(user)
    assert user.magic_login_jti is None
    assert user.magic_login_expires_at is None
    assert user.password_reset_jti is None
    assert user.password_reset_verified_until is None

    otp_verify = client.post(
        "/auth/verify-otp",
        json={**payloads["verify_otp"], "email": user.email},
    )
    assert otp_verify.status_code == 400

    reuse = client.post("/auth/magic-login", json={"token": token})
    assert reuse.status_code == 401
    assert reuse.json()["detail"] == "Invalid or expired magic login link."


def test_magic_login_rejects_expired_link(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)
    issued_at = datetime.now(UTC) - OTP_WINDOW - timedelta(minutes=1)
    token, jti, expires_at = action_tokens.create_magic_login_token(user, issued_at)
    user.magic_login_jti = jti
    user.magic_login_expires_at = expires_at
    db.commit()

    response = client.post("/auth/magic-login", json={"token": token})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired magic login link."


def test_magic_login_rejects_unknown_token(client: TestClient) -> None:
    response = client.post("/auth/magic-login", json={"token": "not-a-token"})

    assert response.status_code == 401
