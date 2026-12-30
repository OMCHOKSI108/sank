from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.api.v1.auth import router as auth_router
from app.api.v1.onboarding import router as onboarding_router
from app.core.config import settings
from app.core.logger import configure_logging, get_logger
from app.db.migrations import upgrade_database
from app.db.seeds import seed_database
from app.db.session import check_database_connection

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logger.info("Starting %s in %s mode", settings.app_name, settings.environment)
    if not check_database_connection():
        logger.warning("API is running without a database connection")
    elif settings.environment.lower() != "test":
        try:
            if settings.auto_run_migrations:
                upgrade_database()
            else:
                logger.info("AUTO_RUN_MIGRATIONS is false; skipping startup Alembic upgrade")
            seed_database()
        except Exception:
            logger.exception("Database startup setup failed; refusing to start")
            raise
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
    openapi_url=None if not settings.is_development else "/openapi.json",
    docs_url=None if not settings.is_development else "/docs",
    redoc_url=None if not settings.is_development else "/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_private_network=True,
)
app.include_router(api_router, prefix="/api")
app.include_router(auth_router)
app.include_router(onboarding_router)


@app.get("/", tags=["health"])
def root() -> dict[str, str]:
    return {"service": settings.app_name, "status": "running"}


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Expose a root health URL for local checks and deployment probes."""
    return {"status": "ok"}
