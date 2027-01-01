"""Explicit Slack bot posts. Never retry a write after uncertain delivery."""
import httpx
from cryptography.fernet import InvalidToken
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.security import decrypt_secret
from app.db.models.user import User
from app.repositories.integration_repository import get_by_user_and_provider


class SlackMessage(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    channel: str = Field(pattern=r"^[CG][A-Z0-9]{8,15}$")
    text: str = Field(min_length=1, max_length=4000)


async def send_message(db: Session, user: User, body: SlackMessage) -> str | None:
    row = get_by_user_and_provider(db, user.id, "slack")
    if not row or not user.workspace_id or row.workspace_id != user.workspace_id:
        raise AuthServiceError("Connect Slack in this workspace first.", 403)
    bot = (row.extra_metadata or {}).get("bot_encrypted")
    if row.status != "connected" or not bot or "chat:write" not in (row.scopes or "").split():
        raise AuthServiceError("Reconnect Slack to grant bot posting.", 403)
    try:
        bot_token = decrypt_secret(bot)
        async with httpx.AsyncClient(timeout=10) as client:
            # A workspace bot can outlive an individual user's Slack authorization.
            check = await client.post(
                "https://slack.com/api/auth.test",
                headers={"Authorization": f"Bearer {decrypt_secret(row.access_token_encrypted)}"},
            )
            check.raise_for_status()
            profile = check.json()
            if (not profile.get("ok") or profile.get("user_id") != row.provider_account_id
                    or not row.external_workspace_id or profile.get("team_id") != row.external_workspace_id):
                raise AuthServiceError("Verify or reconnect your Slack account.", 403)
            response = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {bot_token}"},
                json={**body.model_dump(), "mrkdwn": False, "parse": "none",
                      "unfurl_links": False, "unfurl_media": False},
            )
            if response.status_code == 429:
                raise AuthServiceError("Slack rate limit reached. Try again later.", 429)
            response.raise_for_status()
            result = response.json()
            if result.get("ok") and result.get("ts"):
                link_resp = await client.get(
                    "https://slack.com/api/chat.getPermalink",
                    headers={"Authorization": f"Bearer {bot_token}"},
                    params={"channel": body.channel, "message_ts": result["ts"]},
                )
                if link_resp.status_code == 200:
                    link_json = link_resp.json()
                    if link_json.get("ok") and link_json.get("permalink"):
                        return str(link_json["permalink"])
    except InvalidToken as exc:
        raise AuthServiceError("Reconnect Slack to refresh credentials.", 403) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise AuthServiceError("Delivery unconfirmed. Check Slack before retrying.", 502) from exc
    if result.get("error") in {"not_in_channel", "channel_not_found", "is_archived"}:
        raise AuthServiceError("Check the channel ID and invite the Sank bot to an active channel.", 400)
    if not result.get("ok"):
        raise AuthServiceError("Slack rejected the message. Check bot permissions.", 502)
    return None
