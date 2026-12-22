from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models.role import Role
from app.services.role.role_service import seed_default_roles


def _make_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def test_seed_default_roles_creates_and_restores_missing_roles() -> None:
    engine = _make_engine()
    with Session(engine) as db:
        seed_default_roles(db)
        seed_default_roles(db)

        roles = db.scalars(select(Role)).all()
        assert {role.name for role in roles} == {"Super Admin", "Developer", "USER"}
        assert {role.slug for role in roles} == {"super-admin", "developer", "user"}
        assert all(role.description for role in roles)

        developer_role = db.scalar(select(Role).where(Role.slug == "developer"))
        assert developer_role is not None
        assert developer_role.description

        user_role = db.scalar(select(Role).where(Role.slug == "user"))
        assert user_role is not None
        db.delete(user_role)
        db.commit()

        seed_default_roles(db)
        roles = db.scalars(select(Role)).all()
        assert {role.slug for role in roles} == {"super-admin", "developer", "user"}


def test_seed_default_roles_backfills_missing_descriptions() -> None:
    engine = _make_engine()
    with Session(engine) as db:
        db.add(Role(name="Super Admin", slug="super-admin"))
        db.add(Role(name="Developer", slug="developer"))
        db.add(Role(name="USER", slug="user"))
        db.commit()

        seed_default_roles(db)

        roles = db.scalars(select(Role)).all()
        assert all(role.description for role in roles)
