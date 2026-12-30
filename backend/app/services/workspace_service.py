import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.models.workspace_invitation import WorkspaceInvitation
from app.db.models.workspace_member import WorkspaceMember
from app.core.security import password_context
from app.services.auth import action_tokens
from app.services.email.email_service import send_team_member_credentials_email, send_workspace_invitation_email
from app.services.role.role_service import get_or_create_role
from app.services.workspace_tracking_service import (  # noqa: F401
    _hash_token,
    accept_invitation,
    get_invitation,
    get_workspace_onboarding_overview,
    revoke_member_invitation,
)
from service_constants import DEFAULT_SIGNUP_ROLE_NAME

INVITATION_WINDOW = timedelta(days=7)


def get_workspace_for_admin(db: Session, user: User) -> Workspace:
    if user.workspace_id is None:
        raise AuthServiceError("Complete workspace setup before inviting team members.", 409)
    workspace = db.scalar(
        select(Workspace).options(joinedload(Workspace.members)).where(Workspace.id == user.workspace_id)
    )
    if workspace is None:
        raise AuthServiceError("Workspace not found.", 404)
    membership = next((member for member in workspace.members if member.user_id == user.id), None)
    if membership is None or membership.role != "admin":
        raise AuthServiceError("Only workspace admins can invite team members.", 403)
    return workspace


def create_invitation(db: Session, workspace: Workspace, inviter: User, email: str) -> tuple[WorkspaceInvitation, str]:
    normalized_email = email.strip().lower()
    if normalized_email == inviter.email.strip().lower():
        raise AuthServiceError("You cannot invite your own admin email address.", 400)
    already_member = db.scalar(
        select(User).join(WorkspaceMember, WorkspaceMember.user_id == User.id).where(
            WorkspaceMember.workspace_id == workspace.id, User.email == normalized_email
        )
    )
    if already_member:
        raise AuthServiceError("That user is already a member of this workspace.", 409)
    db.query(WorkspaceInvitation).filter(
        WorkspaceInvitation.workspace_id == workspace.id,
        WorkspaceInvitation.email == normalized_email,
        WorkspaceInvitation.accepted_at.is_(None),
    ).update({WorkspaceInvitation.expires_at: datetime.now(UTC)})
    raw_token = secrets.token_urlsafe(32)
    invitation = WorkspaceInvitation(
        workspace_id=workspace.id,
        invited_by=inviter.id,
        email=normalized_email,
        role="team_member",
        token_hash=_hash_token(raw_token),
        expires_at=datetime.now(UTC) + INVITATION_WINDOW,
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    invite_url = f"{settings.frontend_url.rstrip('/')}/accept-invite?token={raw_token}"
    send_workspace_invitation_email(normalized_email, workspace.name, inviter.first_name, invite_url)
    return invitation, invite_url


def _generate_member_password() -> str:
    upper = secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")
    lower = secrets.choice("abcdefghjkmnpqrstuvwxyz")
    digit = secrets.choice("23456789")
    return f"{upper}{lower}{digit}!{secrets.token_urlsafe(9)}"


def invite_members_with_credentials(
    db: Session,
    workspace: Workspace,
    inviter: User,
    emails: list[str],
) -> list[str]:
    unique_emails: list[str] = []
    for raw in emails:
        normalized = raw.strip().lower()
        if normalized and normalized not in unique_emails:
            unique_emails.append(normalized)
    if not unique_emails:
        raise AuthServiceError("Select at least one team member to send invites.", 400)

    default_role = get_or_create_role(db, DEFAULT_SIGNUP_ROLE_NAME)
    issued_at = datetime.now(UTC)
    inviter_email = inviter.email.strip().lower()
    pending_deliveries: list[tuple[str, str, str]] = []
    for normalized_email in unique_emails:
        if normalized_email == inviter_email:
            raise AuthServiceError("You cannot invite your own admin email address.", 400)
        already_member = db.scalar(
            select(User).join(WorkspaceMember, WorkspaceMember.user_id == User.id).where(
                WorkspaceMember.workspace_id == workspace.id,
                User.email == normalized_email,
            )
        )
        if already_member and already_member.onboarding_completed_at is not None:
            raise AuthServiceError(f"{normalized_email} is already a member of this workspace.", 409)

        generated_password = _generate_member_password()
        user = already_member or db.scalar(select(User).where(User.email == normalized_email))
        if user is None:
            local_part = normalized_email.split("@")[0]
            user = User(
                email=normalized_email,
                first_name=local_part[:100] or "Member",
                last_name="",
                role=default_role,
                hashed_password=password_context.hash(generated_password),
                is_verified=True,
                is_active=True,
                workspace_id=workspace.id,
                organization_name=workspace.company_name,
            )
            db.add(user)
            db.flush()
        else:
            user.hashed_password = password_context.hash(generated_password)
            user.is_verified = True
            user.is_active = True
            user.workspace_id = workspace.id
            user.organization_name = workspace.company_name
            user.onboarding_completed_at = None

        magic_token, jti, expires_at = action_tokens.create_magic_login_token(
            user, issued_at, expires_delta=INVITATION_WINDOW
        )
        user.magic_login_jti = jti
        user.magic_login_expires_at = expires_at

        db.query(WorkspaceInvitation).filter(
            WorkspaceInvitation.workspace_id == workspace.id,
            WorkspaceInvitation.email == normalized_email,
            WorkspaceInvitation.accepted_at.is_(None),
            WorkspaceInvitation.revoked_at.is_(None),
        ).update({WorkspaceInvitation.expires_at: issued_at})

        db.add(
            WorkspaceInvitation(
                workspace_id=workspace.id,
                invited_by=inviter.id,
                email=normalized_email,
                role="team_member",
                token_hash=_hash_token(magic_token),
                expires_at=expires_at,
                sent_at=issued_at,
            )
        )

        if already_member is None:
            db.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role="team_member"))
        pending_deliveries.append((normalized_email, generated_password, magic_token))

    db.commit()
    inviter_label = inviter.username or inviter.first_name or inviter.email
    base_login_url = f"{settings.frontend_url.rstrip('/')}/auth?mode=signin&invite=1"
    for member_email, member_password, magic_token in pending_deliveries:
        login_url = f"{base_login_url}&token={quote(magic_token)}&email={quote(member_email)}"
        send_team_member_credentials_email(
            to_email=member_email, inviter_username=inviter_label,
            workspace_name=workspace.name, password=member_password, login_url=login_url,
        )
    return [email for email, _, _ in pending_deliveries]
