from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.db.models.user import User


class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    __table_args__ = (
        Index("idx_roles_name", "name", unique=True),
        Index("idx_roles_slug", "slug", unique=True),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    users: Mapped[list["User"]] = relationship(back_populates="role")
