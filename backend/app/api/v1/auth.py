from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.user import (
    LoginRequest,
    LoginResponse,
    SignupRequest,
    SignupResponse,
    VerificationResponse,
    VerifyOtpRequest,
)
from app.services.auth_service import AuthServiceError, signup, verify_email, verify_otp
from app.services.login_service import authenticate_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=SignupResponse, status_code=201)
def signup_user(request: SignupRequest, db: Session = Depends(get_db)) -> SignupResponse:  # noqa: B008
    try:
        signup(db, request)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return SignupResponse(message="Verification link sent")


@router.get("/verify-email", response_model=VerificationResponse)
def verify_user_email(
    token: str = Query(..., min_length=1),
    db: Session = Depends(get_db),  # noqa: B008
) -> VerificationResponse:
    try:
        verify_email(db, token=token)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return VerificationResponse(message="Email verified successfully")


@router.post("/verify-otp", response_model=VerificationResponse)
def verify_user_otp(
    request: VerifyOtpRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> VerificationResponse:
    try:
        verify_otp(db, email=str(request.email), otp=request.otp)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return VerificationResponse(message="Email verified successfully")


@router.post("/login", response_model=LoginResponse)
def login_user(
    request: LoginRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> LoginResponse:
    try:
        return authenticate_user(db, request)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
