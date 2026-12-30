import json

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models.discord_guild import DiscordGuildConfig
from app.services.integrations.oauth_state import create_state_token, reset_consumed_state_jtis
from tests.helpers import create_user, create_workspace_for_user


class _FakeResp:
    def __init__(self, data: object) -> None:
        self.status_code = 200
        self._data = data
        self.content = json.dumps(data).encode("utf-8")

    def json(self) -> object:
        return self._data


def test_bot_install_email_sent_until_guild_linked_and_smtp_failure_nonfatal(
    client: TestClient,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reset_consumed_state_jtis()
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.discord_app_id", "app-12345")
    monkeypatch.setattr("app.core.config.settings.discord_client_id", "dc-id")
    monkeypatch.setattr("app.core.config.settings.discord_client_secret", "dc-sec")
    monkeypatch.setattr("app.core.config.settings.clickup_client_id", "cu-id")
    monkeypatch.setattr("app.core.config.settings.clickup_client_secret", "cu-sec")

    async def fake_request(method: str, url: str, **kw: object) -> _FakeResp:
        return _FakeResp({"access_token": "tok", "token_type": "Bearer"})

    async def fake_discord_user(tok: str) -> dict[str, object]:
        return {"id": "d-1", "username": "om"}

    async def fake_cu_user(tok: str) -> dict[str, object]:
        return {"user": {"id": 9, "username": "om", "email": "om@example.com"}}

    async def fake_cu_teams(tok: str) -> list[dict[str, object]]:
        return [{"id": "t-1", "name": "Team"}]

    sent: list[tuple[str, str, str, str]] = []
    monkeypatch.setattr("app.services.integrations.oauth_providers.request_with_retry", fake_request)
    monkeypatch.setattr("app.integrations.discord.oauth_client.get_current_user", fake_discord_user)
    monkeypatch.setattr("app.integrations.clickup.client.get_current_user", fake_cu_user)
    monkeypatch.setattr("app.integrations.clickup.client.get_authorized_teams", fake_cu_teams)
    monkeypatch.setattr(
        "app.services.integrations.oauth_providers.send_discord_bot_install_email",
        lambda to_email, ws_name, url, label: sent.append((to_email, ws_name, url, label)),
    )

    user = create_user(db, email="om_bot@example.com", username="om_bot")
    ws = create_workspace_for_user(db, user, role="admin", slug="bot-mail-ws")

    # ClickUp OAuth sends bot install email when no guild is linked
    st1 = create_state_token(user=user, provider="clickup")
    r1 = client.get("/api/v1/integrations/clickup/callback", params={"code": "c1", "state": st1}, follow_redirects=False)
    assert r1.status_code == 302 and "status=connected" in r1.headers["location"]
    assert len(sent) == 1 and sent[0][0] == "om_bot@example.com"
    assert "client_id=app-12345" in sent[0][2] and "permissions=68608" in sent[0][2]
    assert sent[0][3] == "ClickUp"

    # SMTP failure must not fail OAuth callback
    def boom(*args: object) -> None:
        raise RuntimeError("smtp down")

    monkeypatch.setattr("app.services.integrations.oauth_providers.send_discord_bot_install_email", boom)
    st2 = create_state_token(user=user, provider="discord")
    r2 = client.get("/api/v1/integrations/discord/callback", params={"code": "c2", "state": st2}, follow_redirects=False)
    assert r2.status_code == 302 and "status=connected" in r2.headers["location"]

    # Once a guild IS mapped in discord_guild_configs, email is skipped
    sent.clear()
    monkeypatch.setattr(
        "app.services.integrations.oauth_providers.send_discord_bot_install_email",
        lambda to_email, ws_name, url, label: sent.append((to_email, ws_name, url, label)),
    )
    db.add(DiscordGuildConfig(workspace_id=ws.id, guild_id="g-linked"))
    db.commit()
    st3 = create_state_token(user=user, provider="discord")
    r3 = client.get("/api/v1/integrations/discord/callback", params={"code": "c3", "state": st3}, follow_redirects=False)
    assert r3.status_code == 302 and "status=connected" in r3.headers["location"]
    assert sent == []
