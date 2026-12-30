from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.rate_limit import enforce_rate_limit
from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.user import (
    ChangePasswordRequest, ForgotPasswordRequest, LoginRequest, LoginResponse,
    MagicLoginRequest, MessageResponse, RefreshTokenRequest,
    ResendVerificationRequest, ResetPasswordRequest, SignupRequest,
    SignupResponse, VerificationResponse, VerifyOtpRequest,
)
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
