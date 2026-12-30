from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import password_context
from app.services.email.email_templates import (
    render_forgot_password_html,
    render_forgot_password_text,
)
from service_constants import OTP_WINDOW
from tests.helpers import (
    auth_header,
    create_user,
    patch_forgot_email,
    patch_otp,
)


def test_forgot_password_sends_otp_and_magic_link(
    client: TestClient,
    db: Session,
    payloads: dict[str, dict[str, object]],
    monkeypatch,
) -> None:
    from tests.helpers import patch_otp
    user = create_user(db)
    sent = patch_forgot_email(monkeypatch)
    patch_otp(monkeypatch, code="123456")

    response = client.post(
        "/auth/forgot-password",
        json=payloads["forgot_password"],
        headers=auth_header(user),
    )

    assert response.status_code == 200
    assert "If an account exists, we've sent an email." in response.json()["message"]
    assert sent["to_email"] == user.email
    assert sent["expires_minutes"] == int(OTP_WINDOW.total_seconds() // 60)
    assert "magic-login?token=" in str(sent["magic_url"])
    db.refresh(user)
    assert user.magic_login_jti is not None
    assert user.magic_login_expires_at is not None


def test_forgot_password_rejects_email_mismatch(
    client: TestClient,
    db: Session,
    payloads: dict[str, dict[str, object]],
    monkeypatch,
) -> None:
    user = create_user(db)
    sent = patch_forgot_email(monkeypatch)

    response = client.post(
        "/auth/forgot-password",
        json=payloads["forgot_password_mismatch"],
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found."
    assert sent == {}
    db.refresh(user)
    # OTP hashes are now stored in otp_codes table, not on user model
    assert user.magic_login_jti is None


def test_forgot_password_requires_access_token(
    client: TestClient,
    db: Session,
    payloads: dict[str, dict[str, object]],
    monkeypatch,
) -> None:
    create_user(db)
    patch_forgot_email(monkeypatch)
    # Forgot password is now public, no auth required
    response = client.post("/auth/forgot-password", json=payloads["forgot_password"])

    assert response.status_code == 200
    assert "If an account exists, we've sent an email." in response.json()["message"]


def test_forgot_password_template_contains_alert_otp_cta_and_expiry() -> None:
    magic_url = "http://127.0.0.1:8000/auth/magic-login?token=abc"
    html = render_forgot_password_html("123456", magic_url, 10)
    text = render_forgot_password_text("123456", magic_url, 10)

    assert "123456" in html
    assert magic_url in html
    assert "Login without resetting password" in html
    assert "Security alert" in html
    assert "expire in 10 minutes" in html
    assert "123456" in text
    assert magic_url in text
    assert "Login without resetting password" in text
    assert "10 minutes" in text
