"""Workspace onboarding lifecycle tracking and invitation revocation."""

import hashlib
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AuthServiceError
from app.core.security import password_context
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.models.workspace_invitation import WorkspaceInvitation
from app.db.models.workspace_member import WorkspaceMember
from app.schemas.workspace import (
    WorkspaceMemberSummary,
    WorkspaceMemberSummaryCounts,
    WorkspaceMembersOverview,
)
from app.services.otp.otp_policy import as_utc
from app.services.username.username_service import generate_username


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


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
        inv = latest_invite_by_email.get(user.email.lower())
        invitation_sent_at = (inv.sent_at or inv.created_at) if inv else member.created_at
        invitation_accepted_at = inv.accepted_at if inv else user.first_login_at
        profile_completed_at = user.onboarding_completed_at

        if profile_completed_at is not None:
            status, profile_status = "ACTIVE", "COMPLETED"
            counts.activeMembers += 1
            counts.acceptedInvitations += 1
        elif member.profile_setup_started_at is not None or user.first_login_at is not None:
            status, profile_status = "PROFILE_SETUP_PENDING", "IN_PROGRESS"
            counts.profileSetupPending += 1
            counts.acceptedInvitations += 1
        elif invitation_accepted_at is not None:
            status, profile_status = "ACCEPTED", "NOT_STARTED"
            counts.acceptedInvitations += 1
        elif inv is not None and as_utc(inv.expires_at) <= current_time:
            status, profile_status = "INVITATION_EXPIRED", "NOT_STARTED"
            counts.pendingInvitations += 1
        else:
            status, profile_status = "INVITED", "NOT_STARTED"
            counts.pendingInvitations += 1

        counts.totalInvited += 1
        full_name = f"{user.first_name} {user.last_name}".strip() or user.username or user.email.split("@")[0]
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
                workspaceJoinedAt=member.workspace_joined_at,
                loginCount=user.login_count or 0,
                canResend=status in {"INVITED", "INVITATION_EXPIRED"},
                canRevoke=status in {"INVITED", "INVITATION_EXPIRED", "ACCEPTED", "PROFILE_SETUP_PENDING"},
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
