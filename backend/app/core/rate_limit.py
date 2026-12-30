import threading
import time

from fastapi import HTTPException, Request

from service_constants import RATE_LIMIT_MESSAGE, RATE_LIMIT_WINDOW_SECONDS

# NOTE: Process-local in-memory store. Replace with Redis/shared store before multi-worker scaling.
_attempts: dict[str, list[float]] = {}
_lock = threading.Lock()


def reset_rate_limits() -> None:
    with _lock:
        _attempts.clear()


def _hit(key: str, limit: int, now: float) -> bool:
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    recent = [stamp for stamp in _attempts.get(key, []) if stamp > cutoff]
    if len(recent) >= limit:
        _attempts[key] = recent
        return False
    recent.append(now)
    _attempts[key] = recent
    return True


def enforce_rate_limit(
    request: Request,
    *,
    scope: str,
    account: str,
    per_account: int,
    per_ip: int,
) -> None:
    client_ip = "unknown"
    if request.client and hasattr(request.client, "host"):
        client_ip = request.client.host
    account_key = account.strip().lower()
    now = time.monotonic()
    with _lock:
        account_ok = _hit(f"{scope}:account:{account_key}", per_account, now)
        ip_ok = _hit(f"{scope}:ip:{client_ip}", per_ip, now)
    if not account_ok or not ip_ok:
        raise HTTPException(status_code=429, detail=RATE_LIMIT_MESSAGE)
