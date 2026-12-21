# Database Documentation

This document describes the database functionality that is currently implemented. Update it whenever a real database model, migration, table, column, index, or constraint is added or changed.

## Current implementation

- Database engine: PostgreSQL
- Driver: `psycopg[binary]`
- Connection string: loaded from `backend/.env` through `DATABASE_URL`
- Connection check: `backend/app/db/session.py::check_database_connection`
- ORM: not implemented yet
- Migrations: not implemented yet
- Session factory: not implemented yet

At startup, the FastAPI application checks PostgreSQL availability. A failed check is logged and the API continues running so the failure is visible during local development.

## Connection configuration

```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/sank
```

Production credentials must come from a secret manager or deployment environment. Never commit a real password, API key, or token.

## Current API schema

`backend/app/schemas/user.py` currently defines an API response model only. It does not represent a database table yet:

```python
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
```

There are currently no ORM models or application-managed tables in `backend/app/db/models/`.

## Planned database work

When persistence is implemented, the project is expected to use:

- SQLAlchemy models in `backend/app/db/models/`
- An SQLAlchemy engine and session factory in `backend/app/db/session.py`
- Alembic configuration in `backend/alembic.ini`
- Versioned migrations in `backend/migrations/`
- PostgreSQL with pgvector for semantic retrieval

Do not document planned tables as current schema until the model and migration exist.

## Schema-change workflow

For every implemented schema change:

1. Update the SQLAlchemy model.
2. Create and review an Alembic migration.
3. Update this document with tables, columns, indexes, relationships, and constraints.
4. Add or update tests.
5. Run the migration against a disposable database before deployment.

Example commands after Alembic is installed:

```bash
cd backend
uv run alembic revision --autogenerate -m "describe_the_change"
uv run alembic upgrade head
uv run alembic downgrade -1
```

## Naming conventions

- Tables: plural `snake_case`, for example `users`.
- Columns: `snake_case`, for example `created_at`.
- Primary keys: `id`.
- Foreign keys: `{table}_id`, for example `user_id`.
- Indexes: `idx_{table}_{column}`.
- Timestamps: `created_at` and `updated_at`.

## CI enforcement

The CI workflow checks that database-related changes under `backend/app/db/`, `backend/migrations/`, `backend/app/schemas/`, or `backend/alembic.ini` include an update to this document.

**Last updated:** 2026-12-21
