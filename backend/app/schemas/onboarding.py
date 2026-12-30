from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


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
