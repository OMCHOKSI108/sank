"""Bounded user-scoped reads for Slack, Workspace and standalone Google Chat."""
import asyncio
import re
from datetime import UTC, datetime, timedelta
from itertools import islice, zip_longest

import httpx

from app.core.exceptions import AuthServiceError
from app.services.integrations.oauth_tokens import get_valid_access_token
from app.services.integrations.workspace_oauth import granted_apps
from app.services.memory.adapters.google import GoogleReader
from app.services.memory.schemas import MemoryChunkDTO


async def slack_messages(client, query, limit):
    since = (datetime.now(UTC) - timedelta(days=90)).date()
    response = await client.get("https://slack.com/api/search.messages", params={
        "query": query or f"after:{since}", "sort": "score" if query else "timestamp", "count": limit,
    })
    if response.status_code == 429:
        raise AuthServiceError("Slack rate limit reached. Retry later.", 429)
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise AuthServiceError("Slack search unavailable. Reconnect with search permission.", 403)
    results = []
    for msg in data["messages"]["matches"]:
        channel = msg["channel"]
        if not msg.get("text"):
            continue
        results.append(MemoryChunkDTO(
            source_provider="slack", external_container_id=channel["id"],
            external_item_id=f"{channel['id']}:{msg['ts']}",
            content=f"Slack #{channel.get('name', channel['id'])} {msg.get('username', '')}: {msg['text']}",
            metadata_json={"url": msg.get("permalink"), "timestamp": msg["ts"]},
        ))
    return results


class WorkspaceAdapter:
    def __init__(self, provider):
        self.provider = provider

    async def fetch_for_index(self, db, *, workspace_id, owner_user_id, integration, limit=50):
        return await self._read(db, workspace_id, owner_user_id, integration, "", limit)

    async def query_live(self, db, *, workspace_id, owner_user_id, integration, query, limit=15):
        rows, _ = await self._read(db, workspace_id, owner_user_id, integration, query, limit)
        return rows

    async def _read(self, db, workspace_id, owner, record, query, limit):
        if (record.workspace_id, record.user_id, record.provider, record.status) != (
            workspace_id, owner, self.provider, "connected"
        ):
            raise AuthServiceError("Connection does not belong to this workspace member.", 403)
        if not (record.live_query_enabled if query else record.rag_enabled):
            raise AuthServiceError("Source access disabled.", 403)
        token = await get_valid_access_token(db, owner, self.provider)
        limit = max(1, min(limit, 100))
        async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=4,
                                     limits=httpx.Limits(max_connections=8)) as client:
            if self.provider == "slack":
                try:
                    return await slack_messages(client, query, limit), {}
                except (httpx.HTTPError, KeyError, ValueError) as exc:
                    raise AuthServiceError("Slack message search failed.", 502) from exc
            apps = granted_apps(record.scopes or "")
            if self.provider == "google_chat":
                apps = [app for app in apps if app == "chat"]
            if not apps:
                raise AuthServiceError("Reconnect Google and grant read permissions.", 403)
            reader = GoogleReader(client, self.provider, query, min(limit, 20))
            results = await asyncio.gather(*(reader.read(app) for app in apps), return_exceptions=True)
            failed = [a for a, rows in zip(apps, results) if isinstance(rows, Exception)]
            if len(failed) == len(apps):
                raise AuthServiceError("Google read failed. Check enabled APIs and granted permissions.", 502)
            groups = [rows for rows in results if isinstance(rows, list)]
            rows = [x for group in zip_longest(*groups) for x in group if x]
            if query:
                terms = set(re.findall(r"\w+", query.casefold()))
                rows.sort(key=lambda x: len(terms.intersection(re.findall(r"\w+", x.content.casefold()))), reverse=True)
            return list(islice(rows, limit)), {"failed_apps": failed}
