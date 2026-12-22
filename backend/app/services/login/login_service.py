"""Compatibility exports for login services."""

from app.services.auth.login_service import (
    authenticate_user,
    login_with_magic_token,
    refresh_access_token,
)

__all__ = ["authenticate_user", "login_with_magic_token", "refresh_access_token"]
