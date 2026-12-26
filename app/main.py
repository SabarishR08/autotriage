import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, health, logs
from app.core.config import get_settings
from app.core.database import run_migrations

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> None:
    """
    The main entry-point for the application's lifespan.

    This function is responsible for validating the required configuration,
    running Alembic migrations, and yielding control to the application.

    Args:
        app (FastAPI): The FastAPI application instance.

    Yields:
        None
    """
    try:
        # 1. Validate required config — exits with clear error if misconfigured
        settings = get_settings()
        settings.validate()
        # 2. Run Alembic migrations to head (safe to run on every startup)
        run_migrations()
        yield
    except Exception as exc:
        logger.exception("Unhandled exception during application startup: %s", exc)
        sys.exit(1)


def create_app() -> FastAPI:
    """
    Factory function to create and configure the FastAPI application instance.

    Returns:
        FastAPI: The configured FastAPI application instance.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "Agentless API observability platform. Ingest error logs, correlate "
            "them against a GitHub repo, and generate root-cause analysis and "
            "deploy-ready fixes — no SDK, no sidecar, just a REST endpoint."
        ),
        version="0.2.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

    app.include_router(health.router)
    app.include_router(logs.router)
    app.include_router(analytics.router)

    return app
