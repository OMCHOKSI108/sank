import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models.role import Role
from app.db.models.user import User
from app.schemas.user import SignupRequest, VerifyOtpRequest
from app.services.auth_service import AuthServiceError, signup, verify_email, verify_otp
from app.services.role_service import DEFAULT_ROLE_NAME, get_or_create_role
from app.services.username_service import generate_username
from app.services.welcome_template import render_welcome_html, render_welcome_text

TEST_PAYLOADS = json.loads((Path(__file__).parent / "fixtures/test_payloads.json").read_text())


def test_signup_accepts_strong_password() -> None:
    request = SignupRequest.model_validate(TEST_PAYLOADS["signup"])
    assert request.email == "omchoksi99@gmail.com"


def test_signup_rejects_weak_password() -> None:
    with pytest.raises(ValidationError, match="uppercase"):
        SignupRequest(
            first_name="Sank",
            last_name="User",
            email="user@example.com",
            password="weakpassword123",
        )


def test_signup_verifies_email_and_enforces_otp_schedule(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.auth_service.settings.smtp_enabled", False)
    clock = [datetime.now(UTC)]
    monkeypatch.setattr("app.services.auth_service._now", lambda: clock[0])
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    payload = {**TEST_PAYLOADS["signup"], "email": "rate@example.com"}
    request = SignupRequest.model_validate(payload)

    with Session(engine) as db:
        token = signup(db, request)

        with pytest.raises(AuthServiceError, match="20 seconds"):
            signup(db, request)
        clock[0] += timedelta(seconds=20)
        signup(db, request)

        with pytest.raises(AuthServiceError, match="90 seconds"):
            signup(db, request)
        clock[0] += timedelta(seconds=90)
        signup(db, request)

        with pytest.raises(AuthServiceError, match="15 minutes"):
            signup(db, request)
        clock[0] += timedelta(minutes=15)
        signup(db, request)

        user = db.scalar(select(User))
        assert user is not None
        assert user.verification_attempts == 1
        assert user.verification_cooldown_until is None
        assert user.role.name == "Developer"
        assert db.scalar(select(Role).where(Role.name == "Developer")) is not None

        verify_email(db, token)
        verified_user = db.get(User, user.id)
        assert verified_user is not None
        assert verified_user.is_verified is True
        assert verified_user.username == "om.choksi"


def test_verify_otp_marks_user_verified(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.auth_service.settings.smtp_enabled", False)
    monkeypatch.setattr(
        "app.services.auth_service._create_otp",
        lambda: TEST_PAYLOADS["verify_otp"]["otp"],
    )
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    request = SignupRequest.model_validate(TEST_PAYLOADS["signup"])
    otp_request = VerifyOtpRequest.model_validate(TEST_PAYLOADS["verify_otp"])

    with Session(engine) as db:
        signup(db, request)
        verify_otp(db, email=str(otp_request.email), otp=otp_request.otp)
        user = db.scalar(select(User))
        assert user is not None
        assert user.is_verified is True
        assert user.username == "om.choksi"
        assert user.verification_otp_hash is None


def test_signup_defaults_to_super_admin_role(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.auth_service.settings.smtp_enabled", False)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    request = SignupRequest.model_validate(TEST_PAYLOADS["signup_default_role"])

    with Session(engine) as db:
        signup(db, request)
        user = db.scalar(select(User))
        role = db.scalar(select(Role))

    assert user is not None
    assert role is not None
    assert role.name == DEFAULT_ROLE_NAME
    assert role.slug == "super-admin"
    assert user.role_id == role.id


def test_username_generation_handles_collisions() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        role = get_or_create_role(db, None)
        first = generate_username(db, "Om", "Choksi", "om@example.com")
        assert first == "om.choksi"
        db.add(
            User(
                email="om@example.com",
                username=first,
                hashed_password="hash",
                first_name="Om",
                last_name="Choksi",
                role_id=role.id,
            )
        )
        db.commit()

        second = generate_username(db, "Om", "Choksi", "om2@example.com")
        assert second == "om.choksi2"


def test_welcome_email_template_includes_username_and_link() -> None:
    text = render_welcome_text("om.choksi", "http://localhost:3000")
    html = render_welcome_html("om.choksi", "http://localhost:3000")
    assert "Hello om.choksi" in text
    assert "http://localhost:3000" in text
    assert "Hello om.choksi, welcome!" in html
    assert "http://localhost:3000" in html
