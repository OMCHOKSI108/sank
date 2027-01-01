from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.user import _validate_password_strength


class WorkspaceResponse(BaseModel):
    id: UUID
    name: str
    company_name: str
    slug: str
    industry: str
    company_size: str
    primary_use_case: str
    admin_name: str
    admin_email: str = ""
    admin_username: str | None = None
    member_count: int
    workspace_role: str | None = None


class InvitationRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="team_member", pattern="^team_member$")


class InvitationResponse(BaseModel):
    message: str
    email: EmailStr
    expires_at: datetime


class InvitationPreview(BaseModel):
    workspace_name: str
    company_name: str
    invited_email: EmailStr
    role: str
    expires_at: datetime


class AcceptInvitationRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password_strength(value)


class BatchInviteRequest(BaseModel):
    emails: list[EmailStr] = Field(min_length=1, max_length=50)


class BatchInviteResponse(BaseModel):
    message: str
    invited_emails: list[EmailStr]


class WorkspaceMemberSummary(BaseModel):
    email: EmailStr
    name: str
    role: str
    status: str
    profileSetupStatus: str
    onboarding_complete: bool
    invitationSentAt: datetime | None = None
    invitationAcceptedAt: datetime | None = None
    firstLoginAt: datetime | None = None
    lastLoginAt: datetime | None = None
    profileCompletedAt: datetime | None = None
    workspaceJoinedAt: datetime | None = None
    loginCount: int = 0
    canResend: bool = False
    canRevoke: bool = False


class WorkspaceMemberSummaryCounts(BaseModel):
    totalInvited: int = 0
    pendingInvitations: int = 0
    acceptedInvitations: int = 0
    profileSetupPending: int = 0
    activeMembers: int = 0


class WorkspaceMembersOverview(BaseModel):
    summary: WorkspaceMemberSummaryCounts
    members: list[WorkspaceMemberSummary]
