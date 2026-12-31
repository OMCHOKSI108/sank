"""PKCE helpers, signed OAuth state JWTs, and single-use jti replay guard."""

from __future__ import annotations

import base64
import hashlib
import secrets
import threading
import time
from datetime import datetime
from uuid import UUID, uuid4

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.services.auth.token_utils import decode, encode, now
from service_constants import JWT_PURPOSE_OAUTH_STATE, OAUTH_STATE_WINDOW

# NOTE: Process-local replay guard. Back with Redis SETNX/EX before multi-worker scaling.
_consumed_jtis: dict[str, float] = {}
_jti_lock = threading.Lock()


def reset_consumed_state_jtis() -> None:
    with _jti_lock:
        _consumed_jtis.clear()


def consume_state_jti(jti: str | None, exp: object) -> None:
    """Reject replayed OAuth state JWTs within their expiry window."""
    if not jti:
        raise AuthServiceError("Invalid or expired OAuth state.", 400)
    current = time.time()
    expires_ts = float(exp) if isinstance(exp, (int, float)) else current + OAUTH_STATE_WINDOW.total_seconds()
    with _jti_lock:
        expired = [key for key, deadline in _consumed_jtis.items() if deadline <= current]
        for key in expired:
            _consumed_jtis.pop(key, None)
        if jti in _consumed_jtis:
            raise AuthServiceError("OAuth state has already been used.", 400)
        _consumed_jtis[jti] = expires_ts


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def create_state_token(
    *,
    user: User,
    provider: str,
    code_verifier: str | None = None,
    scopes: tuple[str, ...] = (),
    issued_at: datetime | None = None,
) -> str:
    issued = issued_at or now()
    payload: dict[str, object] = {
        "sub": str(user.id),
        "workspace_id": str(user.workspace_id) if user.workspace_id else None,
        "purpose": JWT_PURPOSE_OAUTH_STATE,
        "provider": provider,
        "jti": str(uuid4()),
        "iat": issued,
        "exp": issued + OAUTH_STATE_WINDOW,
    }
    if scopes:
        payload["grants"] = list(scopes)
    if code_verifier:
        payload["cv"] = code_verifier
    return encode(payload)


def decode_state_token(
    state: str,
    expected_provider: str,
    requested: list[str] | None = None,
) -> tuple[UUID, UUID | None, str | None, str | None, object]:
    payload = decode(
        state,
        JWT_PURPOSE_OAUTH_STATE,
        status_code=400,
        message="Invalid or expired OAuth state.",
    )
    if payload.get("provider") != expected_provider:
        raise AuthServiceError("Invalid or expired OAuth state.", 400)
    try:
        user_id = UUID(str(payload["sub"]))
        ws_raw = payload.get("workspace_id")
        workspace_id = UUID(str(ws_raw)) if ws_raw else None
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired OAuth state.", 400) from exc
    if requested is not None:
        requested.extend(payload.get("grants", []))
    cv = payload.get("cv")
    jti = payload.get("jti")
    return (
        user_id,
        workspace_id,
        str(cv) if isinstance(cv, str) else None,
        str(jti) if isinstance(jti, str) else None,
        payload.get("exp"),
    )
