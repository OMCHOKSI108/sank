from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.helpers import auth_header, create_session_tokens, create_user


def test_change_password_updates_password_and_revokes_sessions(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)
    tokens = create_session_tokens(db, user)
    headers = {"Authorization": f"Bearer {tokens.access_token}"}

    response = client.post(
        "/auth/change-password",
        json={
            "current_password": "Example-Pass-1!",
            "new_password": "New-Example-Pass-1!",
            "confirm_password": "New-Example-Pass-1!",
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Password changed successfully"}
    assert client.get("/auth/me", headers=headers).status_code == 401
    assert (
        client.post("/auth/refresh", json={"refresh_token": tokens.refresh_token}).status_code
        == 401
    )
    assert (
        client.post(
            "/auth/login",
            json={"identifier": user.email, "password": "New-Example-Pass-1!"},
        ).status_code
        == 200
    )


def test_change_password_rejects_wrong_current_password(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)
    response = client.post(
        "/auth/change-password",
        json={
            "current_password": "Wrong-Password-1!",
            "new_password": "New-Example-Pass-1!",
            "confirm_password": "New-Example-Pass-1!",
        },
        headers=auth_header(user),
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Current password is incorrect."


def test_change_password_rejects_same_password(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)
    response = client.post(
        "/auth/change-password",
        json={
            "current_password": "Example-Pass-1!",
            "new_password": "Example-Pass-1!",
            "confirm_password": "Example-Pass-1!",
        },
        headers=auth_header(user),
    )
    assert response.status_code == 400
    assert "different from the current password" in response.json()["detail"]


def test_logout_revokes_refresh_token(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db)
    tokens = create_session_tokens(db, user)

    response = client.post(
        "/auth/logout",
        json={"refresh_token": tokens.refresh_token},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Logged out successfully"}
    assert (
        client.post("/auth/refresh", json={"refresh_token": tokens.refresh_token}).status_code
        == 401
    )


def test_resend_verification_validates_email_and_returns_generic_message(
    client: TestClient,
) -> None:
    assert client.post("/auth/resend-verification", json={}).status_code == 422
    assert client.post("/auth/resend-verification", json={"email": "not-an-email"}).status_code == 422
    ok = client.post("/auth/resend-verification", json={"email": "omchoksi99@gmail.com"})
    assert ok.status_code == 200
    assert ok.json() == {"message": "If an account exists, we've sent a verification email."}
