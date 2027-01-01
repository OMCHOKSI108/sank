import asyncio
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import pytest
from cryptography.fernet import Fernet

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.security import decrypt_secret
from app.rag import rag_pipeline
from app.repositories.integration_repository import get_by_user_and_provider
from app.services.integrations import oauth_profiles, oauth_providers, oauth_tokens
from app.services.integrations.workspace_oauth import APPS, ROOT, google_scopes, granted_apps
from app.services.memory.adapters.google import GoogleReader
from app.services.memory.adapters.registry import get_adapter
from app.services.memory.adapters.workspace import slack_messages
from tests.helpers import auth_header, create_user, create_workspace_for_user


@pytest.mark.parametrize("provider", ["slack", "google_workspace", "google_chat"])
def test_connect_verify_disconnect(provider, client, db, monkeypatch, payloads):
    cfg = payloads["workspace_oauth"]
    user = create_user(db)
    ws = create_workspace_for_user(db, user)
    headers = auth_header(user)
    prefix = "slack" if provider == "slack" else "google"
    monkeypatch.setattr(settings, f"{prefix}_client_id", "test-id")
    monkeypatch.setattr(settings, f"{prefix}_client_secret", "test-secret")
    monkeypatch.setattr(settings, "integration_encryption_key", Fernet.generate_key().decode())
    url = f"/api/v1/integrations/{provider}"
    params = {"apps": cfg["apps"]} if provider == "google_workspace" else {}
    res = client.get(url + "/connect", headers=headers, params=params)
    qs = parse_qs(urlparse(res.json()["authorize_url"]).query)
    if provider == "slack":
        assert qs["user_scope"] == ["search:read"] and qs["scope"] == ["chat:write"]
        assert "team" not in qs
    else:
        assert qs["code_challenge_method"] == ["S256"]
        assert granted_apps(qs["scope"][0]) == (["gmail", "calendar"] if params else ["chat"])

    async def request(method, endpoint, **kwargs):
        if endpoint.endswith("revoke"):
            return httpx.Response(200, json={"ok": True})
        if method == "POST":
            token = {"access_token": "user-grant", "refresh_token": "rotating"}
            if provider == "slack":
                token = {"ok": True, "access_token": "bot", "scope": "chat:write", "token_type": "bot", "authed_user": dict(token, id="U1", scope="search:read")}
            else:
                assert kwargs["data"]["code_verifier"]
                token["scope"] = " ".join(google_scopes("gmail,drive,chat"))
            return httpx.Response(200, json=token)
        assert kwargs["headers"]["Authorization"] == "Bearer user-grant"
        return httpx.Response(200, json=cfg[prefix])

    for module in [oauth_profiles, oauth_providers, oauth_tokens]:
        monkeypatch.setattr(module, "request_with_retry", request)
    callback = client.get(url + "/callback", params={"state": qs["state"][0], "code": cfg["code"]},
                          follow_redirects=False)
    assert "status=connected" in callback.headers["location"]
    record = get_by_user_and_provider(db, user.id, provider)
    assert decrypt_secret(record.access_token_encrypted) == "user-grant"
    if provider == "slack":
        post_url = url + "/messages"
        payload = cfg["post"]
        assert decrypt_secret(record.extra_metadata["bot_encrypted"]) == "bot"
        assert "bot_encrypted" not in client.get("/api/v1/integrations", headers=headers).text
        assert client.post(post_url, headers=headers, json=dict(payload, text=" ")).status_code == 422
        assert client.post(post_url, headers=headers, json=dict(payload, channel="U123")).status_code == 422
        calls = []

        async def post(self, endpoint, **kwargs):
            calls.append(endpoint)
            if endpoint.endswith("auth.test"):
                assert kwargs["headers"]["Authorization"] == "Bearer user-grant"
                result = cfg["slack"]
            else:
                assert endpoint == "https://slack.com/api/chat.postMessage"
                assert kwargs["headers"]["Authorization"] == "Bearer bot"
                assert kwargs["json"]["channel"] == payload["channel"]
                assert kwargs["json"]["text"] == payload["text"]
                result = {"ok": True}
            return httpx.Response(200, json=result, request=httpx.Request("POST", endpoint))

        monkeypatch.setattr(httpx.AsyncClient, "post", post)
        assert client.post(post_url, headers=headers, json=payload).status_code == 200
        assert len(calls) == 2
        record.extra_metadata = None
        db.commit()
        assert client.post(post_url, headers=headers, json=payload).status_code == 403
        assert len(calls) == 2
    if params:
        assert granted_apps(record.scopes) == ["gmail"]
    assert client.get(url + "/verify", headers=headers).json()["verified"]
    assert provider in rag_pipeline.registered_providers()
    with pytest.raises(AuthServiceError):
        asyncio.run(get_adapter(provider).query_live(db, workspace_id=ws.id, owner_user_id=uuid4(),
                                                      integration=record, query="notes"))
    assert client.delete(url, headers=headers).is_success
    assert get_by_user_and_provider(db, user.id, provider) is None


def test_invalid_app_selection():
    with pytest.raises(AuthServiceError):
        google_scopes("gmail,unsupported")
    assert not granted_apps(ROOT + "chat.spaces.readonly")


def test_google_readers():
    async def run():
        responses = {
            "/gmail/v1/users/me/messages": {"messages": [{"id": "m"}]},
            "/gmail/v1/users/me/messages/m": {"snippet": "notes"},
            "/calendar/v3/calendars/primary/events": {"items": [{"id": "e", "summary": "notes"}]},
            "/v1/people/me/connections": {"connections": [{"resourceName": "people/p", "names": [{"displayName": "notes"}]}]},
            "/tasks/v1/users/@me/lists": {"items": [{"id": "l"}]},
            "/tasks/v1/lists/l/tasks": {"items": [{"id": "t", "title": "notes"}]},
            "/v1/spaces": {"spaces": [{"name": "spaces/s"}]},
            "/v1/spaces/s/messages": {"messages": [{"name": "spaces/s/messages/m", "text": "notes"}]},
            "/v2/conferenceRecords": {"conferenceRecords": [{"name": "conferenceRecords/a", "space": "notes"}]},
            "/v1/courses": {"courses": [{"id": "c", "name": "notes"}]},
            "/v1/forms/form": {"items": [{"title": "notes"}]},
            "/drive/v3/files": {"files": [{"id": kind, "name": kind, "mimeType": "application/vnd.google-apps." + kind}
                                           for kind in ["document", "presentation", "spreadsheet", "form"]]},
        }

        def respond(req):
            if req.url.path.endswith("/export"):
                return httpx.Response(200, text="notes")
            return httpx.Response(200, json=responses[req.url.path])

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            reader = GoogleReader(http, "google_workspace", "notes", 10)
            results = await asyncio.gather(*(reader.read(key) for key in APPS))
            assert all(results)
            assert sum(map(len, results)) == 11
            assert all("notes" in row.content for group in results for row in group)

    asyncio.run(run())


def test_slack_search():
    def respond(req):
        assert req.url.params["query"] == "roadmap"
        msg = {"text": "roadmap", "channel": {"id": "C1"}, "ts": "123.4"}
        return httpx.Response(200, json={"ok": True, "messages": {"matches": [msg]}})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
            assert (await slack_messages(http, "roadmap", 1))[0].external_item_id == "C1:123.4"

    asyncio.run(run())


@pytest.mark.parametrize("indexed,expected", [(False, "live"), (True, "both")])
def test_new_source_skips_empty_index(indexed, expected):
    from app.services.memory.schemas import ActiveSource
    from app.services.memory.source_router import route_sources

    source = ActiveSource(provider="slack", display_name="Slack", description="Messages",
                          has_indexed_chunks=indexed, supports_live_fetch=True, live_query_enabled=True)
    decision = asyncio.run(route_sources("Find roadmap notes", [source]))
    assert decision.selected[0].mode == expected
