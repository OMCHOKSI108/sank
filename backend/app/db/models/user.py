from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.db.models.role import Role

if TYPE_CHECKING:
    from app.db.models.user_integration import UserIntegration
    from app.db.models.workspace import Workspace
    from app.db.models.workspace_member import WorkspaceMember


class User(Base, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = (
        Index("idx_users_email", "email", unique=True),
        Index("idx_users_username", "username", unique=True),
        Index("idx_users_role_id", "role_id"),
        Index("idx_users_workspace_slug", "workspace_slug", unique=True),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    secondary_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    profile_photo: Mapped[str | None] = mapped_column(Text, nullable=True)
    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("roles.id", name="fk_users_role_id_roles"),
        nullable=False,
    )
    role: Mapped[Role] = relationship(back_populates="users")
    organization_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    team_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    workspace_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    workspace_slug: Mapped[str | None] = mapped_column(String(120), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    company_size: Mapped[str | None] = mapped_column(String(50), nullable=True)
    primary_use_case: Mapped[str | None] = mapped_column(String(80), nullable=True)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    integrations_setup_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    integrations_skipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    workspace_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", name="fk_users_workspace_id_workspaces"), nullable=True
    )
    workspace: Mapped["Workspace | None"] = relationship(foreign_keys=[workspace_id])
    workspace_memberships: Mapped[list["WorkspaceMember"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    last_verification_request_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    verification_attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    verification_cooldown_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    email_verification_jti: Mapped[str | None] = mapped_column(String(64), nullable=True)
    password_reset_verified_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    password_reset_jti: Mapped[str | None] = mapped_column(String(64), nullable=True)
    magic_login_jti: Mapped[str | None] = mapped_column(String(64), nullable=True)
    magic_login_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    first_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    login_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    integrations: Mapped[list["UserIntegration"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
