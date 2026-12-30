FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ARG PORT_BE=8000
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    PORT_BE=${PORT_BE} \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini service_constants.py ./
COPY migrations ./migrations
COPY app ./app
# app/schemas/user.py reads tests/fixtures/test_payloads.json for OpenAPI examples.
COPY tests/fixtures ./tests/fixtures

RUN useradd --create-home --shell /bin/bash appuser
USER appuser

EXPOSE ${PORT_BE}

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT_BE:-8000}"]
