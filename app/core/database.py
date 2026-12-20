"""
Database engine, session factory, and initialisation.

Supports SQLite (dev/test) and Postgres (production) via DATABASE_URL.
Postgres gets connection pool tuning and pool_pre_ping to recycle stale
connections silently (important on managed Postgres where connections can
be dropped between requests).
"""

from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# SQLite engine configuration options
SQLITE_CONNECT_ARGS = {"check_same_thread": False}

# Postgres connection pool tuning constants
POSTGRES_POOL_PRE_PING = True
POSTGRES_POOL_SIZE = 10
POSTGRES_MAX_OVERFLOW = 20
POSTGRES_POOL_RECYCLE = 1800  # Force-recycle connections older than 30 minutes

_is_sqlite = "sqlite" in settings.DATABASE_URL

if _is_sqlite:
    # SQLite: disable the same-thread check so FastAPI's thread pool works,
    # use a StaticPool replacement in tests (conftest overrides the dependency).
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=SQLITE_CONNECT_ARGS,
    )
else:
    # Postgres (and other production DBs): tune the connection pool using defined constants.
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=POSTGRES_POOL_PRE_PING,
        pool_size=POSTGRES_POOL_SIZE,
        max_overflow=POSTGRES_MAX_OVERFLOW,
        pool_recycle=POSTGRES_POOL_RECYCLE,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a DB session per request, always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations() -> None:
    """
    Run Alembic migrations at startup (upgrade to head).

    Uses an absolute path to alembic.ini so this works regardless of the
    process working directory (important in containerised environments).
    """
    from alembic import command
    from alembic.config import Config

    # Resolve alembic.ini relative to this file's location:
    # database.py lives at app/core/database.py
    # alembic.ini lives at the project root (two levels up)
    project_root = Path(__file__).resolve().parent.parent.parent
    ini_path = project_root / "alembic.ini"

    alembic_cfg = Config(str(ini_path))
    command.upgrade(alembic_cfg, "head")
