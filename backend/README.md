# Backend

Production-oriented FastAPI backend structure.

## Run locally

```bash
deactivate 2>/dev/null || true
uv venv .venv
uv sync --extra dev
uv run uvicorn app.main:app --reload
```

The backend loads configuration from `backend/.env` and uses the separate `backend/.venv` environment.

If PostgreSQL is unavailable, startup logs a warning and the API continues running. If PostgreSQL reports `password authentication failed`, update `POSTGRES_PASSWORD` and `DATABASE_URL` in `backend/.env` to match the credentials of your local PostgreSQL user.

Run unit tests with:

```bash
uv run pytest
```

