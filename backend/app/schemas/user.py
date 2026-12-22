import json
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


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


class SignupRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [_load_signup_example()]
        }
    )

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    phone_number: str | None = Field(default=None, max_length=32)
    role: str | None = Field(default=None, max_length=100)
    organization_name: str | None = Field(default=None, max_length=255)
    team_size: int | None = Field(default=None, ge=1)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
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


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class VerificationResponse(BaseModel):
    message: str
