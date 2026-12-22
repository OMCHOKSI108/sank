from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette import status
from sqlalchemy.orm import Session

from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.user import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    MagicLoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SignupRequest,
    SignupResponse,
    VerifyOtpRequest,
    VerificationResponse,
)
from app.services.auth.auth_service import resend_verification as auth_resend_verification, verify_otp
from app.services.auth.password_reset_service import forgot_password
from app.services.auth.login_service import authenticate_user, refresh_access_token, login_with_magic_token
from app.services.auth.password_reset_service import reset_password
from app.services.auth.account_service import delete_account
from app.core.exceptions import AuthServiceError
from app.core.rate_limit import enforce_rate_limit
from app.services.auth.token_service import revoke_refresh_token

router = APIRouter(prefix="/auth", tags=["auth"])


def _http_error(exc: HTTPException | AuthServiceError) -> HTTPException:
    if isinstance(exc, AuthServiceError):
        return HTTPException(status_code=exc.status_code, detail=exc.message)
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.post("/signup", response_model=SignupResponse, status_code=201)
def signup_user(request: SignupRequest, db: Session = Depends(get_db)) -> SignupResponse:  # noqa: B008
    try:
        from app.services.auth.auth_service import signup
        signup(db, request)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return SignupResponse(message="Verification link sent")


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
def login_user(request: LoginRequest, db: Session = Depends(get_db),  # noqa: B008
) -> LoginResponse:  # noqa: B008
    enforce_rate_limit(
        Request,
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
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:  # noqa: B008
    enforce_rate_limit(
        Request,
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
    credentials: HTTPAuthorizationCredentials,  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:  # noqa: B008
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        revoke_refresh_token(db, credentials.credentials)
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="Logged out successfully")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:  # noqa: B008
    try:
        reset_password(db, request, now=datetime.now(UTC))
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
        "role": current_user.role.name if current_user.role else None,
        "is_active": current_user.is_active,
        "is_verified": current_user.is_verified,
    }


@router.post("/resend-verification", response_model=MessageResponse)
def resend_verification(
    request: dict,
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:  # noqa: B008
    email = str(request.get("email", "")).strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    try:
        auth_resend_verification(db, email, now=datetime.now(UTC))
    except (HTTPException, AuthServiceError) as exc:
        raise _http_error(exc) from exc
    return MessageResponse(message="If an account exists, we've sent a verification email.")