# Database Schema Documentation

> **IMPORTANT**: This file must be kept up-to-date with all database schema changes. Any coding agent working on this project MUST update this file when modifying the database schema, adding new tables, or changing existing columns.

## Database Overview

- **Database**: PostgreSQL
- **ORM**: SQLAlchemy (planned)
- **Connection**: Configured via `DATABASE_URL` in `backend/app/core/config.py`
- **Session Management**: `backend/app/db/session.py`

## Connection Configuration

The database connection is configured in `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    database_url: str  # PostgreSQL connection string
    # Example: postgresql+psycopg://user:password@localhost:5432/sank
```

The connection string format:
- **Development**: `postgresql+psycopg://user:password@localhost:5432/sank`
- **Production**: Use environment variables or secrets management

## Current Schema

### Tables

#### 1. users (Planned - Not yet implemented in ORM)

Based on the Pydantic schema in `backend/app/schemas/user.py`:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| id | SERIAL | NO | Primary key, auto-incrementing |
| email | VARCHAR(255) | NO | User's email address (unique) |
| is_active | BOOLEAN | NO | Whether the user account is active |
| created_at | TIMESTAMP | NO | Record creation timestamp |
| updated_at | TIMESTAMP | NO | Last update timestamp |

**Pydantic Schema** (API Layer):
```python
# backend/app/schemas/user.py
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
```

**SQLAlchemy Model** (To be implemented):
```python
# backend/app/db/models/user.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.db.base import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

### Indexes

| Table | Column | Index Type |
|-------|--------|------------|
| users | id | PRIMARY KEY |
| users | email | UNIQUE |
| users | is_active | BTREE |

## Migrations

Database migrations are managed using Alembic (to be set up).

### Migration Workflow

1. **Create a new migration** (after modifying models):
   ```bash
   cd backend
   alembic revision --autogenerate -m "description_of_changes"
   ```

2. **Apply migrations**:
   ```bash
   alembic upgrade head
   ```

3. **Downgrade migrations**:
   ```bash
   alembic downgrade -1
   ```

### Migration Files Location

- Migrations directory: `backend/migrations/`
- Alembic configuration: `backend/alembic.ini` (to be created)

## Database Operations

### Checking Connection

The backend includes a database connection check in `backend/app/db/session.py`:

```python
def check_database_connection() -> bool:
    """Check PostgreSQL availability and log a useful startup message."""
```

### Session Factory

Database sessions are created via:
```python
from app.db.session import SessionLocal

db = SessionLocal()
try:
    # Use db here
finally:
    db.close()
```

## Environment Setup

### Local Development

1. Install PostgreSQL locally or use Docker:
   ```bash
   docker run --name sank-db -e POSTGRES_PASSWORD=password -e POSTGRES_USER=sank -e POSTGRES_DB=sank -p 5432:5432 -d postgres:15
   ```

2. Set environment variables in `.env`:
   ```bash
   DATABASE_URL=postgresql+psycopg://sank:password@localhost:5432/sank
   ```

3. Install dependencies:
   ```bash
   uv pip install psycopg2-binary sqlalchemy alembic
   ```

## Instructions for Coding Agents

### ⚠️ MANDATORY: Update This File

**EVERY TIME** you make changes to the database schema, you MUST:

1. **Update this DATABASE.md file** with:
   - New tables added
   - Columns added/removed/modified
   - Indexes created/dropped
   - Relationships between tables
   - Any schema constraints

2. **Create a migration** if using Alembic:
   ```bash
   alembic revision --autogenerate -m "your_change_description"
   ```

3. **Test the migration** locally before committing

4. **Include the DATABASE.md changes** in your commit

### Schema Change Checklist

- [ ] Updated DATABASE.md with new/changed tables
- [ ] Updated DATABASE.md with new/changed columns
- [ ] Updated DATABASE.md with new/changed indexes
- [ ] Created migration file (if using Alembic)
- [ ] Tested migration locally
- [ ] Verified all existing tests pass
- [ ] Updated any affected API schemas (Pydantic models)

### Naming Conventions

- **Tables**: snake_case, plural (e.g., `users`, `posts`, `comments`)
- **Columns**: snake_case (e.g., `user_id`, `created_at`, `is_active`)
- **Primary Keys**: `id` (SERIAL/BIGSERIAL)
- **Foreign Keys**: `{referenced_table}_id` (e.g., `user_id` for Users table)
- **Timestamps**: `created_at`, `updated_at`
- **Indexes**: `idx_{table}_{column}` (e.g., `idx_users_email`)

### Common Patterns

#### Timestamps

All tables should have:
```python
created_at = Column(DateTime(timezone=True), server_default=func.now())
updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

#### Soft Delete

If implementing soft delete:
```python
is_deleted = Column(Boolean, default=False, nullable=False)
deleted_at = Column(DateTime(timezone=True), nullable=True)
```

## Data Types Reference

| Python Type | PostgreSQL Type | SQLAlchemy Type |
|-------------|-----------------|-----------------|
| int | INTEGER | Integer |
| str | VARCHAR | String |
| bool | BOOLEAN | Boolean |
| float | FLOAT | Float |
| datetime | TIMESTAMP | DateTime |
| date | DATE | Date |
| bytes | BYTEA | LargeBinary |
| list | ARRAY | ARRAY |
| dict | JSON | JSON |
| UUID | UUID | UUID |

## Current Status

- [x] Database connection infrastructure in place
- [x] Pydantic schemas defined for API layer
- [ ] SQLAlchemy ORM models implemented
- [ ] Alembic migrations set up
- [ ] Initial database schema created

## Next Steps

1. Implement SQLAlchemy models in `backend/app/db/models/`
2. Set up Alembic for migrations
3. Create initial migration
4. Add more tables as needed (e.g., posts, comments, etc.)
5. Update this file with each change

---

**Last Updated**: $(date)
**Maintainer**: Coding Agents (MUST keep this file current)
