from datetime import UTC, datetime
import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings

from app.core.exceptions import AuthServiceError
from app.core.rate_limit import enforce_rate_limit
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.models.workspace_member import WorkspaceMember
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.user import (
    ChangePasswordRequest, ForgotPasswordRequest, LoginRequest, LoginResponse,
    MagicLoginRequest, MemberProfileRequest, MessageResponse, RefreshTokenRequest,
    ResendVerificationRequest, OnboardingRequest, OnboardingResponse, ResetPasswordRequest,
    SignupRequest, SignupResponse, VerificationResponse, VerifyOtpRequest,
)
from app.services.username.username_service import generate_username
from app.services.auth.account_service import delete_account
from app.services.auth.auth_service import (
    resend_verification as auth_resend_verification, signup, verify_email, verify_otp,
)
from app.services.auth.login_service import (
    authenticate_user, login_with_magic_token, refresh_access_token,
)
from app.services.auth.password_reset_service import (
    change_password as auth_change_password, forgot_password, reset_password,
)
from app.services.auth.token_service import revoke_refresh_token

router = APIRouter(prefix="/auth", tags=["auth"])


def _http_error(exc: HTTPException | AuthServiceError) -> HTTPException:
    if isinstance(exc, AuthServiceError):
        return HTTPException(status_code=exc.status_code, detail=exc.message)
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.post("/signup", response_model=SignupResponse, status_code=201)
def signup_user(request: SignupRequest, db: Session = Depends(get_db)) -> SignupResponse:  # noqa: B008
    try:
        signup(db, request)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return SignupResponse(message="Verification link sent")


@router.get("/verify-email")
def verify_user_email(
    token: str = Query(..., min_length=1),
    db: Session = Depends(get_db),  # noqa: B008
) -> RedirectResponse:
    try:
        verify_email(db, token)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    target = f"{settings.frontend_url.rstrip('/')}/auth?mode=signin&verified=1"
    return RedirectResponse(url=target, status_code=302)


@router.post("/verify-otp", response_model=VerificationResponse)
def verify_user_otp(
    request: VerifyOtpRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> VerificationResponse:  # noqa: B008
    try:
        reset_token = verify_otp(db, email=str(request.email), otp=request.otp)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    if reset_token:
        return VerificationResponse(message="OTP verified successfully", reset_token=reset_token)
    return VerificationResponse(message="Email verified successfully")


@router.post("/login", response_model=LoginResponse)
def login_user(
    request: LoginRequest,
    http_request: Request,
    db: Session = Depends(get_db),  # noqa: B008
) -> LoginResponse:
    enforce_rate_limit(
        http_request,
        scope="login",
        account=str(request.identifier).strip().lower(),
        per_account=5,
        per_ip=20,
    )
    try:
        return authenticate_user(db, request)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc


@router.post("/refresh", response_model=LoginResponse)
def refresh_token(request: RefreshTokenRequest, db: Session = Depends(get_db),  # noqa: B008
) -> LoginResponse:  # noqa: B008
    try:
        return refresh_access_token(db, request.refresh_token)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc


@router.post("/forgot-password", response_model=MessageResponse)
def request_password_reset(
    request: ForgotPasswordRequest,
    http_request: Request,
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    enforce_rate_limit(
        http_request,
        scope="forgot",
        account=str(request.email).strip().lower(),
        per_account=3,
        per_ip=10,
    )
    try:
        forgot_password(db, request, now=datetime.now(UTC))
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="If an account exists, we've sent an email.")


@router.post("/reset-password", response_model=MessageResponse)
def reset_user_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:  # noqa: B008
    try:
        reset_password(db, request, now=datetime.now(UTC))
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="Password reset successfully")


@router.post("/magic-login", response_model=LoginResponse)
def magic_login(request: MagicLoginRequest, db: Session = Depends(get_db),  # noqa: B008
) -> LoginResponse:  # noqa: B008
    try:
        return login_with_magic_token(db, request.token)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc


@router.delete("/account/{user_id}", response_model=MessageResponse)
def delete_user_account(
    user_id: UUID,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:  # noqa: B008
    try:
        delete_account(db, current_user, user_id)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="Account deleted successfully")


@router.post("/logout", response_model=MessageResponse)
def logout_user(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        revoke_refresh_token(db, request.refresh_token)
        db.commit()
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="Logged out successfully")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        auth_change_password(db, current_user, request, now=datetime.now(UTC))
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="Password changed successfully")


@router.get("/me", response_model=dict)
def get_me(current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict:  # noqa: B008
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "username": current_user.username,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "secondary_email": current_user.secondary_email,
        "profile_photo": current_user.profile_photo,
        "workspace_id": str(current_user.workspace_id) if current_user.workspace_id else None,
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


@router.post("/resend-verification", response_model=MessageResponse)
def resend_verification(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        auth_resend_verification(db, str(request.email).lower(), now=datetime.now(UTC))
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="If an account exists, we've sent a verification email.")
