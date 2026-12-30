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
from app.schemas.workspace import (
    WorkspaceMemberSummary,
    WorkspaceMemberSummaryCounts,
    WorkspaceMembersOverview,
)
from app.services.auth import action_tokens
from app.services.email.email_service import send_team_member_credentials_email, send_workspace_invitation_email
from app.services.otp.otp_policy import as_utc
from app.services.role.role_service import get_or_create_role
from app.services.username.username_service import generate_username
from service_constants import DEFAULT_SIGNUP_ROLE_NAME

INVITATION_WINDOW = timedelta(days=7)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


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


def get_invitation(db: Session, token: str) -> WorkspaceInvitation:
    invitation = db.scalar(
        select(WorkspaceInvitation).options(joinedload(WorkspaceInvitation.workspace)).where(
            WorkspaceInvitation.token_hash == _hash_token(token)
        )
    )
    if invitation is None or invitation.accepted_at is not None or invitation.expires_at <= datetime.now(UTC):
        raise AuthServiceError("This invitation is invalid or expired.", 400)
    return invitation


def accept_invitation(db: Session, invitation: WorkspaceInvitation, first_name: str, last_name: str, password: str) -> User:
    existing = db.scalar(select(User).where(User.email == invitation.email))
    if existing and existing.is_verified:
        raise AuthServiceError("An account already exists for this email. Please sign in and ask an admin to add you.", 409)
    if existing is None:
        existing = User(email=invitation.email, is_verified=True, is_active=True)
        db.add(existing)
    existing.first_name = first_name.strip()
    existing.last_name = last_name.strip()
    existing.hashed_password = password_context.hash(password)
    existing.username = generate_username(db, existing.first_name, existing.last_name, existing.email)
    existing.workspace_id = invitation.workspace_id
    existing.organization_name = invitation.workspace.company_name
    db.flush()
    db.add(WorkspaceMember(workspace_id=invitation.workspace_id, user_id=existing.id, role=invitation.role))
    invitation.accepted_at = datetime.now(UTC)
    db.commit()
    return existing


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
            to_email=member_email,
            inviter_username=inviter_label,
            workspace_name=workspace.name,
            password=member_password,
            login_url=login_url,
        )
    return [email for email, _, _ in pending_deliveries]


def get_workspace_onboarding_overview(
    db: Session,
    workspace: Workspace,
    admin_user: User,
    now: datetime | None = None,
) -> WorkspaceMembersOverview:
    current_time = now or datetime.now(UTC)
    invitations = db.scalars(
        select(WorkspaceInvitation)
        .where(
            WorkspaceInvitation.workspace_id == workspace.id,
            WorkspaceInvitation.revoked_at.is_(None),
        )
        .order_by(WorkspaceInvitation.created_at.desc())
    ).all()
    latest_invite_by_email: dict[str, WorkspaceInvitation] = {}
    for inv in invitations:
        key = inv.email.lower()
        if key not in latest_invite_by_email:
            latest_invite_by_email[key] = inv

    members_out: list[WorkspaceMemberSummary] = []
    counts = WorkspaceMemberSummaryCounts()

    for member in workspace.members:
        if member.user_id == admin_user.id:
            continue
        user = member.user
        email_key = user.email.lower()
        inv = latest_invite_by_email.get(email_key)

        invitation_sent_at = (inv.sent_at or inv.created_at) if inv else member.created_at
        invitation_accepted_at = inv.accepted_at if inv else user.first_login_at
        profile_completed_at = user.onboarding_completed_at
        workspace_joined_at = member.workspace_joined_at

        if profile_completed_at is not None:
            status = "ACTIVE"
            profile_status = "COMPLETED"
            counts.activeMembers += 1
            counts.acceptedInvitations += 1
        elif member.profile_setup_started_at is not None or user.first_login_at is not None:
            status = "PROFILE_SETUP_PENDING"
            profile_status = "IN_PROGRESS"
            counts.profileSetupPending += 1
            counts.acceptedInvitations += 1
        elif invitation_accepted_at is not None:
            status = "ACCEPTED"
            profile_status = "NOT_STARTED"
            counts.acceptedInvitations += 1
        elif inv is not None and as_utc(inv.expires_at) <= current_time:
            status = "INVITATION_EXPIRED"
            profile_status = "NOT_STARTED"
            counts.pendingInvitations += 1
        else:
            status = "INVITED"
            profile_status = "NOT_STARTED"
            counts.pendingInvitations += 1

        counts.totalInvited += 1
        full_name = f"{user.first_name} {user.last_name}".strip() or user.username or user.email.split("@")[0]
        can_manage_invite = status in {"INVITED", "INVITATION_EXPIRED", "ACCEPTED", "PROFILE_SETUP_PENDING"}
        members_out.append(
            WorkspaceMemberSummary(
                email=user.email,
                name=full_name,
                role=member.role,
                status=status,
                profileSetupStatus=profile_status,
                onboarding_complete=profile_completed_at is not None,
                invitationSentAt=invitation_sent_at,
                invitationAcceptedAt=invitation_accepted_at,
                firstLoginAt=user.first_login_at,
                lastLoginAt=user.last_login_at,
                profileCompletedAt=profile_completed_at,
                workspaceJoinedAt=workspace_joined_at,
                loginCount=user.login_count or 0,
                canResend=status in {"INVITED", "INVITATION_EXPIRED"},
                canRevoke=can_manage_invite,
            )
        )

    return WorkspaceMembersOverview(summary=counts, members=members_out)


def revoke_member_invitation(db: Session, workspace: Workspace, email: str) -> None:
    normalized_email = email.strip().lower()
    now = datetime.now(UTC)
    member = db.scalar(
        select(WorkspaceMember)
        .join(User, WorkspaceMember.user_id == User.id)
        .where(
            WorkspaceMember.workspace_id == workspace.id,
            User.email == normalized_email,
        )
    )
    if member is not None and member.user.onboarding_completed_at is not None:
        raise AuthServiceError("Cannot revoke an invitation for an already active member.", 409)

    invitations = db.scalars(
        select(WorkspaceInvitation).where(
            WorkspaceInvitation.workspace_id == workspace.id,
            WorkspaceInvitation.email == normalized_email,
            WorkspaceInvitation.revoked_at.is_(None),
        )
    ).all()
    if member is None and not invitations:
        raise AuthServiceError("Pending invitation not found.", 404)

    for inv in invitations:
        inv.revoked_at = now

    if member is not None:
        member.user.magic_login_jti = None
        member.user.magic_login_expires_at = None
        if member.user.workspace_id == workspace.id:
            member.user.workspace_id = None
        db.delete(member)

    db.commit()
