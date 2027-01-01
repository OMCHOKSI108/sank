from datetime import UTC, datetime
import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.models.workspace_member import WorkspaceMember
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.onboarding import MemberProfileRequest, OnboardingRequest, OnboardingResponse
from app.schemas.user import MessageResponse
from app.services.username.username_service import generate_username

router = APIRouter(prefix="/auth", tags=["onboarding"])


@router.get("/me", response_model=dict)
def get_me(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict:  # noqa: B008
    ws_role = (
        db.query(WorkspaceMember.role)
        .filter(
            WorkspaceMember.workspace_id == current_user.workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
        .scalar()
        if current_user.workspace_id
        else None
    )
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "username": current_user.username,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "secondary_email": current_user.secondary_email,
        "profile_photo": current_user.profile_photo,
        "workspace_id": str(current_user.workspace_id) if current_user.workspace_id else None,
        "workspace_role": ws_role,
        "role": current_user.role.name if current_user.role else None,
        "is_active": current_user.is_active,
        "is_verified": current_user.is_verified,
        "workspace_name": current_user.workspace_name,
        "workspace_slug": current_user.workspace_slug,
        "company_name": current_user.organization_name,
        "industry": current_user.industry,
        "company_size": current_user.company_size,
        "primary_use_case": current_user.primary_use_case,
        "onboarding_complete": current_user.onboarding_completed_at is not None,
        "integrations_setup_complete": current_user.integrations_setup_completed_at is not None,
        "integrations_skipped": current_user.integrations_skipped_at is not None,
    }


@router.post("/member-setup/integrations", response_model=MessageResponse)
def finish_member_integrations(
    skipped: bool = False,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    now = datetime.now(UTC)
    if skipped:
        if current_user.integrations_skipped_at is None:
            current_user.integrations_skipped_at = now
    else:
        current_user.integrations_setup_completed_at = now
    db.commit()
    return MessageResponse(message="Integrations step recorded")


@router.post("/member-setup/start", response_model=MessageResponse)
def start_member_setup(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    if current_user.workspace_id is not None and current_user.onboarding_completed_at is None:
        membership = (
            db.query(WorkspaceMember)
            .filter(
                WorkspaceMember.workspace_id == current_user.workspace_id,
                WorkspaceMember.user_id == current_user.id,
            )
            .first()
        )
        if membership is not None and membership.profile_setup_started_at is None:
            membership.profile_setup_started_at = datetime.now(UTC)
            db.commit()
    return MessageResponse(message="Member setup started")


@router.patch("/member-profile", response_model=OnboardingResponse)
def complete_member_profile(
    request: MemberProfileRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> OnboardingResponse:
    now = datetime.now(UTC)
    parts = request.name.strip().split(maxsplit=1)
    current_user.first_name = parts[0]
    current_user.last_name = parts[1] if len(parts) > 1 else ""
    current_user.secondary_email = str(request.secondary_email).lower() if request.secondary_email else None
    current_user.profile_photo = request.profile_photo
    if not current_user.username:
        current_user.username = generate_username(
            db, current_user.first_name, current_user.last_name, current_user.email
        )
    current_user.onboarding_completed_at = now
    if current_user.workspace_id is not None:
        membership = (
            db.query(WorkspaceMember)
            .filter(
                WorkspaceMember.workspace_id == current_user.workspace_id,
                WorkspaceMember.user_id == current_user.id,
            )
            .first()
        )
        if membership is not None and membership.workspace_joined_at is None:
            membership.workspace_joined_at = now
    db.commit()
    return OnboardingResponse(message="Profile updated successfully", workspace_id=current_user.workspace_id)


@router.patch("/onboarding", response_model=OnboardingResponse)
def complete_onboarding(
    request: OnboardingRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> OnboardingResponse:
    slug = re.sub(r"[^a-z0-9-]", "", request.workspace_slug.lower()).strip("-")
    if slug != request.workspace_slug:
        raise HTTPException(status_code=422, detail="Workspace URL must use lowercase letters, numbers, and hyphens.")
    existing = db.query(User).filter(User.workspace_slug == slug, User.id != current_user.id).first()
    if existing:
        raise HTTPException(status_code=409, detail="That workspace URL is already in use.")

    current_user.workspace_name = request.workspace_name.strip()
    current_user.organization_name = request.company_name.strip()
    current_user.industry = request.industry
    current_user.company_size = request.company_size
    current_user.workspace_slug = slug
    current_user.primary_use_case = request.primary_use_case
    current_user.onboarding_completed_at = datetime.now(UTC)
    workspace = current_user.workspace
    if workspace is None:
        workspace = Workspace(
            name=current_user.workspace_name,
            company_name=current_user.organization_name,
            slug=slug,
            industry=current_user.industry,
            company_size=current_user.company_size,
            primary_use_case=current_user.primary_use_case,
            created_by=current_user.id,
        )
        db.add(workspace)
        db.flush()
        current_user.workspace_id = workspace.id
        db.add(WorkspaceMember(workspace_id=workspace.id, user_id=current_user.id, role="admin"))
    else:
        workspace.name = current_user.workspace_name
        workspace.company_name = current_user.organization_name
        workspace.slug = slug
        workspace.industry = current_user.industry
        workspace.company_size = current_user.company_size
        workspace.primary_use_case = current_user.primary_use_case
    db.commit()
    return OnboardingResponse(message="Workspace created successfully", workspace_id=workspace.id)
