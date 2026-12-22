import json
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models.role import Role
from app.db.models.user import User
from app.schemas.user import SignupRequest
from app.services.auth.auth_service import AuthServiceError, signup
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


def test_signup_rejects_role_name_payload() -> None:
    with pytest.raises(ValidationError):
        SignupRequest.model_validate(TEST_PAYLOADS["signup_role_name"])


def test_signup_endpoint_rejects_role_name_payload(
    client: TestClient,
    payloads: dict[str, dict[str, object]],
) -> None:
    response = client.post("/auth/signup", json=payloads["signup_role_name"])

    assert response.status_code == 422


def test_signup_accepts_role_id_alias() -> None:
    payload = {
        key: value
        for key, value in TEST_PAYLOADS["signup"].items()
        if key != "role_id"
    }
    role_id = "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    request = SignupRequest.model_validate({**payload, "role": role_id})

    assert request.role_id == UUID(role_id)


def test_signup_uses_existing_role_id_without_creating_duplicates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.services.auth.auth_service.settings.smtp_enabled", False)
    engine = _make_engine()

    with Session(engine) as db:
        developer = get_or_create_role(db, "Developer")
        db.commit()
        payload = {**TEST_PAYLOADS["signup"], "role_id": str(developer.id)}
        request = SignupRequest.model_validate(payload)

        signup(db, request)

        user = db.scalar(select(User))
        assert user is not None
        assert user.role_id == developer.id
        roles = db.scalars(select(Role).where(Role.slug.like("developer%"))).all()
        assert len(roles) == 1


def test_signup_rejects_unknown_role_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.auth.auth_service.settings.smtp_enabled", False)
    engine = _make_engine()

    with Session(engine) as db:
        request = SignupRequest.model_validate(TEST_PAYLOADS["signup_unknown_role_id"])
        with pytest.raises(AuthServiceError) as error:
            signup(db, request)

        assert error.value.status_code == 400
        assert error.value.message == "Invalid role."
        assert db.scalar(select(User)) is None
        assert db.scalars(select(Role)).all() == []
