from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.workspace import (
    AcceptInvitationRequest,
    BatchInviteRequest,
    BatchInviteResponse,
    InvitationPreview,
    InvitationRequest,
    InvitationResponse,
    WorkspaceMembersOverview,
    WorkspaceResponse,
)
from app.services.workspace_service import (
    accept_invitation,
    create_invitation,
    get_invitation,
    get_workspace_for_admin,
    get_workspace_onboarding_overview,
    invite_members_with_credentials,
    revoke_member_invitation,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("/me", response_model=WorkspaceResponse)
def get_my_workspace(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> WorkspaceResponse:
    workspace = db.scalar(
        select(Workspace).options(joinedload(Workspace.members)).where(Workspace.id == current_user.workspace_id)
    ) if current_user.workspace_id else None
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace setup is incomplete.")
    admin = next((member.user for member in workspace.members if member.role == "admin"), current_user)
    my_member = next((member for member in workspace.members if member.user_id == current_user.id), None)
    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        company_name=workspace.company_name,
        slug=workspace.slug,
        industry=workspace.industry,
        company_size=workspace.company_size,
        primary_use_case=workspace.primary_use_case,
        admin_name=f"{admin.first_name} {admin.last_name}".strip(),
        admin_email=admin.email,
        admin_username=admin.username,
        member_count=len(workspace.members),
        workspace_role=my_member.role if my_member else None,
    )


@router.post("/me/members/invite-batch", response_model=BatchInviteResponse, status_code=201)
def invite_team_members_batch(
    request: BatchInviteRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> BatchInviteResponse:
    try:
        workspace = get_workspace_for_admin(db, current_user)
        invited = invite_members_with_credentials(
            db, workspace, current_user, [str(email) for email in request.emails]
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return BatchInviteResponse(message="Team member credentials sent", invited_emails=invited)


@router.get("/me/members", response_model=WorkspaceMembersOverview)
def list_workspace_members(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> WorkspaceMembersOverview:
    try:
        workspace = get_workspace_for_admin(db, current_user)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return get_workspace_onboarding_overview(db, workspace, current_user)


@router.delete("/me/members/{email}", response_model=dict)
def revoke_workspace_member_invitation(
    email: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, str]:
    try:
        workspace = get_workspace_for_admin(db, current_user)
        revoke_member_invitation(db, workspace, email)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return {"message": "Invitation revoked"}


@router.post("/me/invitations", response_model=InvitationResponse, status_code=201)
def invite_team_member(
    request: InvitationRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> InvitationResponse:
    try:
        workspace = get_workspace_for_admin(db, current_user)
        invitation, _ = create_invitation(db, workspace, current_user, str(request.email))
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return InvitationResponse(message="Invitation sent", email=invitation.email, expires_at=invitation.expires_at)


@router.get("/invitations/{token}", response_model=InvitationPreview)
def preview_invitation(token: str, db: Session = Depends(get_db)) -> InvitationPreview:
    try:
        invitation = get_invitation(db, token)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return InvitationPreview(
        workspace_name=invitation.workspace.name,
        company_name=invitation.workspace.company_name,
        invited_email=invitation.email,
        role=invitation.role,
        expires_at=invitation.expires_at,
    )


@router.post("/invitations/{token}/accept", response_model=dict)
def accept_workspace_invitation(
    token: str,
    request: AcceptInvitationRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, str]:
    try:
        invitation = get_invitation(db, token)
        user = accept_invitation(db, invitation, request.first_name, request.last_name, request.password)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return {"message": "Invitation accepted", "username": user.username or "", "email": user.email}
