"""Discord Interactions Ed25519 signature verification and command dispatcher."""

from __future__ import annotations

from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from service_constants import (
    DISCORD_EPHEMERAL_FLAG,
    DISCORD_INTERACTION_COMMAND,
    DISCORD_INTERACTION_PING,
    DISCORD_RESPONSE_CHANNEL_MESSAGE,
    DISCORD_RESPONSE_DEFERRED_CHANNEL_MESSAGE,
    DISCORD_RESPONSE_PONG,
)


def verify_discord_signature(
    *,
    signature_hex: str,
    timestamp: str,
    body: bytes,
    public_key_hex: str | None = None,
) -> bool:
    """Verify Discord Ed25519 request signature against `X-Signature-Timestamp` + raw body."""
    key_hex = (public_key_hex if public_key_hex is not None else settings.discord_public_key).strip()
    if not key_hex:
        raise AuthServiceError("Discord public key is not configured.", 503)
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(key_hex))
        key.verify(bytes.fromhex(signature_hex), timestamp.encode("utf-8") + body)
        return True
    except (ValueError, InvalidSignature):
        return False


def _reply(content: str, *, ephemeral: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {"content": content}
    if ephemeral:
        data["flags"] = DISCORD_EPHEMERAL_FLAG
    return {"type": DISCORD_RESPONSE_CHANNEL_MESSAGE, "data": data}


def _defer(*, ephemeral: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {"flags": DISCORD_EPHEMERAL_FLAG} if ephemeral else {}
    return {"type": DISCORD_RESPONSE_DEFERRED_CHANNEL_MESSAGE, "data": data}


def _is_share_enabled(data: dict[str, Any]) -> bool:
    for opt in data.get("options") or []:
        if str(opt.get("name") or "").lower() == "share":
            return bool(opt.get("value"))
    return False


def handle_interaction(payload: dict[str, Any]) -> dict[str, Any]:
    """Handle incoming Discord webhook interactions (PING and slash commands)."""
    kind = payload.get("type")
    if kind == DISCORD_INTERACTION_PING:
        return {"type": DISCORD_RESPONSE_PONG}
    if kind != DISCORD_INTERACTION_COMMAND:
        return _reply("Unsupported interaction type.")

    data = payload.get("data") or {}
    name = str(data.get("name") or "").lower()
    if name == "ping":
        return _reply("Pong from Sank Discord bot.")
    if name == "sank":
        # Ephemeral deferred ack by default unless `share: true` is passed.
        return _defer(ephemeral=not _is_share_enabled(data))
    return _reply(f"Unknown command: /{name}")
