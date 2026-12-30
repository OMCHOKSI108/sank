from datetime import UTC, datetime, timedelta

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models.discord_guild import DiscordGuildConfig
from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace import Workspace
from app.db.models.workspace_invitation import WorkspaceInvitation
from app.db.models.workspace_member import WorkspaceMember
from app.db.session import get_db
from app.dependencies.auth import require_superadmin, require_workspace_admin
from tests.helpers import auth_header, create_user, create_workspace_for_user


def test_rbac_dependencies_enforce_superadmin_and_workspace_admin(db: Session) -> None:
    probe = FastAPI()
    probe.dependency_overrides[get_db] = lambda: db

    @probe.get("/super")
    def super_route(_: object = Depends(require_superadmin)) -> dict[str, str]:
        return {"ok": "super"}

    @probe.get("/ws-admin")
    def ws_admin_route(ws: Workspace = Depends(require_workspace_admin)) -> dict[str, str]:  # noqa: B008
        return {"workspace_id": str(ws.id)}

    client = TestClient(probe)
    super_user = create_user(db, email="sa@example.com", username="sa", role_name="Super Admin")
    ws = create_workspace_for_user(db, super_user, role="admin")
    member = create_user(db, email="mem@example.com", username="mem", role_name="USER")
    member.workspace_id = ws.id
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=member.id, role="team_member"))
    db.commit()

    assert client.get("/super").status_code == 401
    assert client.get("/super", headers=auth_header(member)).status_code == 403
    assert client.get("/super", headers=auth_header(super_user)).status_code == 200

    assert client.get("/ws-admin").status_code == 401
    assert client.get("/ws-admin", headers=auth_header(member)).status_code == 403
    assert client.get("/ws-admin", headers=auth_header(super_user)).json() == {"workspace_id": str(ws.id)}


def test_db_check_and_unique_constraints(db: Session) -> None:
    db.execute(text("PRAGMA foreign_keys = ON"))
    user = create_user(db)
    ws = create_workspace_for_user(db, user, role="admin")

    with pytest.raises(IntegrityError):
        db.add(
            UserIntegration(
                workspace_id=ws.id,
                user_id=user.id,
                provider="invalid_provider",
                provider_account_id="1",
                access_token_encrypted="enc",
                status="connected",
            )
        )
        db.flush()
    db.rollback()
    db.execute(text("PRAGMA foreign_keys = ON"))
    db.add(SourceDefinition(provider="discord", display_name="Discord", description="chat"))
    db.commit()

    with pytest.raises(IntegrityError):
        db.add(
            UserIntegration(
                workspace_id=ws.id,
                user_id=user.id,
                provider="discord",
                provider_account_id="1",
                access_token_encrypted="enc",
                status="bogus_status",
            )
        )
        db.flush()
    db.rollback()

    with pytest.raises(IntegrityError):
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
        db.flush()
    db.rollback()

    with pytest.raises(IntegrityError):
        db.add(
            WorkspaceInvitation(
                workspace_id=ws.id,
                invited_by=user.id,
                email="invite@example.com",
                role="team_member",
                token_hash="too-short",
                expires_at=datetime.now(UTC) + timedelta(days=1),
            )
        )
        db.flush()
    db.rollback()

    db.add(DiscordGuildConfig(workspace_id=ws.id, guild_id="dup-guild"))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(DiscordGuildConfig(workspace_id=ws.id, guild_id="dup-guild"))
        db.flush()
    db.rollback()


def test_cross_workspace_user_cannot_verify_or_delete_other_workspace_integration(
    client: TestClient,
    db: Session,
) -> None:
    user = create_user(db, email="cross@example.com", username="cross")
    ws_a = create_workspace_for_user(db, user, role="admin", slug="ws-cross-a")
    ws_b = Workspace(
        name="Other WS",
        company_name="Other Inc",
        slug="ws-cross-b",
        industry="Software",
        company_size="1-10",
        primary_use_case="ops",
        created_by=user.id,
    )
    db.add(ws_b)
    db.flush()
    db.add(
        UserIntegration(
            workspace_id=ws_b.id,
            user_id=user.id,
            provider="discord",
            provider_account_id="acc-1",
            access_token_encrypted="enc",
            status="connected",
        )
    )
    db.commit()
    assert user.workspace_id == ws_a.id
    assert client.get("/api/v1/integrations/discord/verify", headers=auth_header(user)).status_code == 403
    assert client.delete("/api/v1/integrations/discord", headers=auth_header(user)).status_code == 403
