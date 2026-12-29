import json
from pathlib import Path
from uuid import UUID

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


def _load_payload(name: str) -> dict[str, object]:
    """Load a canonical API payload from the test fixtures."""
    payload_path = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "test_payloads.json"
    with payload_path.open(encoding="utf-8") as payload_file:
        payloads = json.load(payload_file)
    return payloads[name]


def _load_signup_example() -> dict[str, object]:
    return _load_payload("signup")


def _load_verify_otp_example() -> dict[str, object]:
    return _load_payload("verify_otp")


def _load_login_example() -> dict[str, object]:
    return _load_payload("login")


def _load_forgot_password_example() -> dict[str, object]:
    return _load_payload("forgot_password")


def _load_reset_password_example() -> dict[str, object]:
    return _load_payload("reset_password")


def _validate_password_strength(value: str) -> str:
    checks = {
        "uppercase": any(character.isupper() for character in value),
        "lowercase": any(character.islower() for character in value),
        "number": any(character.isdigit() for character in value),
        "special": any(not character.isalnum() for character in value),
    }
    missing = [name for name, passed in checks.items() if not passed]
    if missing:
        raise ValueError("Password must contain uppercase, lowercase, number, and special character")
    return value


class SignupRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [_load_signup_example()]
        },
    )

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    phone_number: str | None = Field(default=None, max_length=32)
    role_id: UUID | None = Field(
        default=None,
        validation_alias=AliasChoices("role_id", "role"),
        description="UUID of an existing role from the roles table",
    )
    organization_name: str | None = Field(default=None, max_length=255)
    team_size: int | None = Field(default=None, ge=1)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        return _validate_password_strength(value)


class SignupResponse(BaseModel):
    message: str


class VerifyOtpRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [_load_verify_otp_example()]
        }
    )

    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [_load_login_example()]
        }
    )

    identifier: str = Field(
        min_length=1,
        max_length=320,
        description="Registered email address or generated username",
    )
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    username: str | None = None
    role: str | None = None
    is_active: bool
    onboarding_complete: bool = False
    workspace_id: UUID | None = None


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in: int
    refresh_expires_in: int | None = None
    user: UserResponse


class OnboardingRequest(BaseModel):
    workspace_name: str = Field(min_length=2, max_length=255)
    company_name: str = Field(min_length=2, max_length=255)
    industry: str = Field(min_length=2, max_length=100)
    company_size: str = Field(min_length=1, max_length=50)
    workspace_slug: str = Field(min_length=3, max_length=120, pattern=r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
    primary_use_case: str = Field(min_length=2, max_length=80)
    position: str | None = Field(default=None, max_length=100)


class OnboardingResponse(BaseModel):
    message: str
    onboarding_complete: bool = True
    workspace_id: UUID | None = None


class MemberProfileRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    secondary_email: EmailStr | None = None
    profile_photo: str | None = Field(default=None, max_length=2_000_000)


class VerificationResponse(BaseModel):
    message: str
    reset_token: str | None = None


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [_load_forgot_password_example()]
        }
    )

    email: EmailStr


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_load_forgot_password_example()]})

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict()

    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str | None = Field(default=None, max_length=128)
    reset_token: str = Field(
        min_length=1,
        validation_alias=AliasChoices("reset_token", "token"),
    )

    @model_validator(mode="after")
    def validate_reset_request(self) -> "ResetPasswordRequest":
        if self.confirm_password is not None and self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        _validate_password_strength(self.new_password)
        return self


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class MagicLoginRequest(BaseModel):
    token: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def validate_change_request(self) -> "ChangePasswordRequest":
        if self.confirm_password is not None and self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        _validate_password_strength(self.new_password)
        return self
