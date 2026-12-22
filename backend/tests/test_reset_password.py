from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from pathlib import Path
import json

from tests.helpers import (
    create_user,
    create_session_tokens,
    patch_otp,
)


# Load test payloads
TEST_PAYLOADS = json.loads(
    (Path(__file__).parent / "fixtures/test_payloads.json").read_text()
)

payloads = TEST_PAYLOADS


def test_reset_password_without_token_returns_422(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)
    reset_payload = payloads["reset_password"]

    before_verify = client.post("/auth/reset-password", json=reset_payload)
    assert before_verify.status_code == 422  # no reset_token provided


def test_forgot_password_returns_generic_message(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)

    response = client.post(
        "/auth/forgot-password",
        json=payloads["forgot_password"],
    )

    assert response.status_code == 200
    assert "If an account exists, we've sent an email." in response.json()["message"]


def test_reset_password_with_valid_token(
    client: TestClient,
    db: Session,
    monkeypatch,
) -> None:
    from tests.helpers import create_session_tokens
    user = create_user(db)
    old_tokens = create_session_tokens(db, user)
    patch_otp(monkeypatch, code=str(payloads["verify_otp"]["otp"]))

    # First verify OTP via forgot-password flow
    sent = client.post(
        "/auth/forgot-password",
        json=payloads["forgot_password"],
    )
    assert sent.status_code == 200
    assert "If an account exists, we've sent an email." in sent.json()["message"]

    # Verify OTP to get reset token
    verify = client.post(
        "/auth/verify-otp",
        json=payloads["verify_otp"],
    )
    assert verify.status_code == 200
    reset_token = verify.json()["reset_token"]
    assert reset_token

    # Reset password with token
    reset_payload = {**payloads["reset_password_with_token"], "reset_token": reset_token}
    response = client.post("/auth/reset-password", json=reset_payload)
    assert response.status_code == 200
    assert response.json() == {"message": "Password reset successfully"}

    # Old login should fail
    old_login = client.post(
        "/auth/login",
        json={"identifier": user.email, "password": "Example-Pass-1!"},
    )
    assert old_login.status_code == 401

    # New login should work with new password
    new_login = client.post(
        "/auth/login",
        json={"identifier": user.email, "password": "New-Example-Pass-1!"},
    )
    assert new_login.status_code == 200

    # Refresh token from old login should fail
    refresh = client.post(
        "/auth/refresh",
        json={"refresh_token": old_tokens.refresh_token},
    )
    assert refresh.status_code == 401

    db.refresh(user)
    assert user.magic_login_jti is None
    assert user.password_reset_verified_until is None
    assert user.password_reset_jti is None


def test_reset_password_rejects_same_password(
    client: TestClient,
    db: Session,
    monkeypatch,
) -> None:
    user = create_user(db)
    patch_otp(monkeypatch, code=str(payloads["verify_otp"]["otp"]))

    # First verify OTP via forgot-password flow
    sent = client.post(
        "/auth/forgot-password",
        json=payloads["forgot_password"],
    )
    assert sent.status_code == 200

    verify = client.post(
        "/auth/verify-otp",
        json=payloads["verify_otp"],
    )
    assert verify.status_code == 200
    reset_token = verify.json()["reset_token"]

    # Reset with same password should fail
    same = client.post(
        "/auth/reset-password",
        json={**payloads["reset_password_same"], "reset_token": reset_token},
    )
    assert same.status_code == 400
    assert "different from the current password" in same.json()["detail"]


def test_reset_password_reports_mismatch_before_strength_error(
    client: TestClient,
) -> None:
    response = client.post(
        "/auth/reset-password",
        json={
            "new_password": "KING@1234789",
            "confirm_password": "KINg@1234789",
            "reset_token": "placeholder-token",
        },
    )
    assert response.status_code == 422
    assert "Passwords do not match" in response.json()["detail"][0]["msg"]


def test_reset_token_expires_in_15_minutes_and_rejects_magic_token(
    client: TestClient,
    db: Session,
    monkeypatch,
) -> None:
    from jose import jwt

    from app.core.config import settings
    from app.services.auth import action_tokens

    user = create_user(db)
    patch_otp(monkeypatch, code=str(payloads["verify_otp"]["otp"]))
    client.post("/auth/forgot-password", json=payloads["forgot_password"])
    verify = client.post("/auth/verify-otp", json=payloads["verify_otp"])
    assert verify.status_code == 200
    reset_token = verify.json()["reset_token"]
    claims = jwt.decode(
        reset_token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
    assert claims["purpose"] == "password_reset"
    assert claims["exp"] - claims["iat"] == 15 * 60

    magic_token, _, _ = action_tokens.create_magic_login_token(user)
    wrong_type = client.post(
        "/auth/reset-password",
        json={**payloads["reset_password_with_token"], "reset_token": magic_token},
    )
    assert wrong_type.status_code == 400
    assert wrong_type.json()["detail"] == "Invalid or expired password reset token."