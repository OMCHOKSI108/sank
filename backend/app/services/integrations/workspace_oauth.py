"""Read-only user grants and tenant-safe reconnection for workspace sources."""
from app.core.exceptions import AuthServiceError
from app.repositories import integration_repository
from app.services.memory.chunk_repository import delete_memories_for_integration

ROOT = "https://www.googleapis.com/auth/"
APPS = {
    "gmail": ("gmail.readonly",),
    "drive": ("drive.readonly",),
    "calendar": ("calendar.events.readonly",),
    "chat": ("chat.spaces.readonly", "chat.messages.readonly"),
    "meet": ("meetings.space.readonly",),
    "contacts": ("contacts.readonly",),
    "tasks": ("tasks.readonly",),
    "classroom": ("classroom.courses.readonly",),
}
SLACK_SCOPES = ("search:read",)


def google_scopes(apps: str) -> tuple[str, ...]:
    selected = set(apps.split(","))
    if not selected or not selected <= APPS.keys():
        raise AuthServiceError("Choose supported Google Workspace apps.", 400)
    return ("openid", "email", *(ROOT + s for key, values in APPS.items() if key in selected for s in values))


def granted_apps(scopes: str) -> list[str]:
    granted = set(scopes.split())
    return [app for app, values in APPS.items() if all(ROOT + s in granted for s in values)]


def user_grant(provider, data, requested):
    if provider == "slack":
        user = data.get("authed_user") or {}
        if not data.get("ok") or not user.get("access_token") or not user.get("id"):
            raise AuthServiceError("Slack did not grant user access. Check user scopes.", 403)
        return {**user, "authed_user": {"id": user["id"]}, "team": data.get("team") or {}}
    if provider in {"google_workspace", "google_chat"}:
        allowed = set(requested).intersection(data.get("scope", "").split())
        if not granted_apps(" ".join(allowed)):
            raise AuthServiceError("Grant access to at least one selected Google app.", 403)
        data["scope"] = " ".join(sorted(allowed))
    return data


def reset_changed_grant(db, user, provider, account, team, scopes, refresh):
    old = integration_repository.get_by_user_and_provider(db, user.id, provider)
    if not old:
        return None
    same = (old.workspace_id, old.provider_account_id, old.external_workspace_id) == (user.workspace_id, account, team)
    if same and set((old.scopes or "").split()) == set(scopes.split()):
        return old.refresh_token_encrypted if not refresh else None
    delete_memories_for_integration(db, workspace_id=old.workspace_id, user_id=user.id, provider=provider)
    old.sync_cursor = {}
    old.last_indexed_at = None
    return None
