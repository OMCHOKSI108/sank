from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.refresh_token import RefreshToken
from app.db.models.user import User
from app.services.auth.token_service import create_access_token
from tests.helpers import auth_header, create_session_tokens, create_user


def _superadmin(db: Session) -> User:
    return create_user(
        db,
        email="admin@example.com",
        username="super.admin",
        role_name="Super Admin",
    )


def test_superadmin_can_delete_account_and_refresh_tokens(
    client: TestClient,
    db: Session,
) -> None:
    admin = _superadmin(db)
    target = create_user(db, email="target@example.com", username="target.user")
    target_id = target.id
    create_session_tokens(db, target)

    response = client.delete(f"/auth/account/{target_id}", headers=auth_header(admin))

    assert response.status_code == 200
    assert response.json() == {"message": "Account deleted successfully"}
    assert db.get(User, target_id) is None
    remaining = db.scalars(
        select(RefreshToken).where(RefreshToken.user_id == target_id)
    ).all()
    assert remaining == []


def test_non_superadmin_cannot_delete_account(client: TestClient, db: Session) -> None:
    actor = create_user(db, email="actor@example.com", username="actor.user")
    target = create_user(db, email="target@example.com", username="target.user")

    response = client.delete(f"/auth/account/{target.id}", headers=auth_header(actor))

    assert response.status_code == 403
    assert response.json()["detail"] == "Only Superadmin can delete accounts."
    assert db.get(User, target.id) is not None


def test_delete_account_returns_404_for_unknown_uuid(
    client: TestClient,
    db: Session,
) -> None:
    admin = _superadmin(db)
    response = client.delete(f"/auth/account/{uuid4()}", headers=auth_header(admin))

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found."


def test_delete_account_rejects_invalid_uuid(client: TestClient, db: Session) -> None:
    admin = _superadmin(db)
    response = client.delete("/auth/account/not-a-uuid", headers=auth_header(admin))

    assert response.status_code == 422


def test_delete_account_rejects_self_deletion(client: TestClient, db: Session) -> None:
    admin = _superadmin(db)
    response = client.delete(f"/auth/account/{admin.id}", headers=auth_header(admin))

    assert response.status_code == 400
    assert response.json()["detail"] == "You cannot delete your own account."
    assert db.get(User, admin.id) is not None


@pytest.mark.parametrize("mode", ["missing", "invalid", "expired"])
def test_delete_account_requires_valid_access_token(
    client: TestClient,
    db: Session,
    mode: str,
) -> None:
    admin = _superadmin(db)
    target = create_user(db, email="target@example.com", username="target.user")
    headers: dict[str, str] = {}
    if mode == "invalid":
        headers = {"Authorization": "Bearer not-a-real-token"}
    elif mode == "expired":
        issued_at = datetime.now(UTC) - timedelta(hours=2)
        token, _ = create_access_token(admin, issued_at)
        headers = {"Authorization": f"Bearer {token}"}

    response = client.delete(f"/auth/account/{target.id}", headers=headers)

    assert response.status_code == 401
    assert db.get(User, target.id) is not None
