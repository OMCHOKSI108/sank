import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import password_context
from app.db.base import Base
from app.db.models.user import User
from app.db.session import get_db
from app.main import app
from app.schemas.user import LoginRequest
from app.services.auth.auth_service import AuthServiceError
from app.services.auth.login_service import authenticate_user
from app.services.role.role_service import get_or_create_role

TEST_PAYLOADS = json.loads((Path(__file__).parent / "fixtures/test_payloads.json").read_text())


def _make_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def _add_user(db: Session, *, verified: bool = True, active: bool = True) -> User:
    signup = TEST_PAYLOADS["signup"]
    role = get_or_create_role(db, None)
    user = User(
        email=signup["email"],
        username="om.choksi",
        hashed_password=password_context.hash(signup["password"]),
        first_name=signup["first_name"],
        last_name=signup["last_name"],
        role_id=role.id,
        is_verified=verified,
        is_active=active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.mark.parametrize("payload_key", ["login", "login_username"])
def test_login_accepts_email_or_username(payload_key: str) -> None:
    engine = _make_engine()
    with Session(engine) as db:
        _add_user(db)
        request = LoginRequest.model_validate(TEST_PAYLOADS[payload_key])
        result = authenticate_user(db, request)

    assert result.token_type == "bearer"
    assert result.expires_in == settings.jwt_access_expire_minutes * 60
    assert result.user.username == "om.choksi"
    payload = jwt.decode(
        result.access_token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
    assert payload["purpose"] == "access"
    assert payload["sub"]


def test_login_rejects_invalid_password() -> None:
    engine = _make_engine()
    with Session(engine) as db:
        _add_user(db)
        request = LoginRequest.model_validate(
            {**TEST_PAYLOADS["login"], "password": "Wrong-Password-1!"}
        )
        with pytest.raises(AuthServiceError) as error:
            authenticate_user(db, request)

    assert error.value.status_code == 401


@pytest.mark.parametrize(
    ("verified", "active", "message"),
    [
        (False, True, "verify"),
        (True, False, "inactive"),
    ],
)
def test_login_rejects_unverified_or_inactive_user(
    verified: bool,
    active: bool,
    message: str,
) -> None:
    engine = _make_engine()
    with Session(engine) as db:
        _add_user(db, verified=verified, active=active)
        request = LoginRequest.model_validate(TEST_PAYLOADS["login"])
        with pytest.raises(AuthServiceError, match=message) as error:
            authenticate_user(db, request)

    assert error.value.status_code == 403


def test_login_endpoint_returns_token() -> None:
    engine = _make_engine()
    with Session(engine) as db:
        _add_user(db)
        app.dependency_overrides[get_db] = lambda: db
        try:
            response = TestClient(app).post("/auth/login", json=TEST_PAYLOADS["login"])
        finally:
            app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["username"] == "om.choksi"
