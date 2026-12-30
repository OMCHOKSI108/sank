from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.session import get_db
from app.services.auth.account_service import is_superadmin
from app.services.auth.token_service import get_user_from_access_token
from app.services.workspace_service import get_workspace_for_admin

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return get_user_from_access_token(db, credentials.credentials)
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def require_superadmin(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> User:
    """Allow access only to users with the global Super Admin role."""
    if not is_superadmin(current_user):
        raise HTTPException(status_code=403, detail="Super Admin access required.")
    return current_user


def require_workspace_admin(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> Workspace:
    """Allow access only to admins of the authenticated user's active workspace."""
    try:
        return get_workspace_for_admin(db, current_user)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
