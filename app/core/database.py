"""
Database engine, session factory, and initialisation.

Supports SQLite (dev/test) and Postgres (production) via DATABASE_URL.
Postgres gets connection pool tuning and pool_pre_ping to recycle stale
connections silently (important on managed Postgres where connections can
be dropped between requests).
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import get_settings

# Engine connection pool configuration constants (PostgreSQL / production DBs)
# Issue a lightweight SELECT 1 before handing out a connection to recycle stale connections.
POOL_PRE_PING: bool = True
# Number of steady-state connections kept open in the pool.
POOL_SIZE: int = 10
# Maximum overflow connections permitted during traffic spikes.
MAX_OVERFLOW: int = 20
# Recycle connections older than 30 minutes to stay within idle timeouts (in seconds).
POOL_RECYCLE: int = 1800

# SQLite connection arguments: disable same-thread check so FastAPI's thread pool works.
SQLITE_CONNECT_ARGS: dict[str, bool] = {"check_same_thread": False}

# SessionLocal configuration constants for SQLAlchemy sessionmaker.
SESSION_AUTOCOMMIT: bool = False
SESSION_AUTOFLUSH: bool = False

settings = get_settings()

_is_sqlite = "sqlite" in settings.DATABASE_URL

if _is_sqlite:
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=SQLITE_CONNECT_ARGS,
    )
else:
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=POOL_PRE_PING,
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        pool_recycle=POOL_RECYCLE,
    )

SessionLocal = sessionmaker(
    autocommit=SESSION_AUTOCOMMIT,
    autoflush=SESSION_AUTOFLUSH,
    bind=engine,
)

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
    import os
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    # Resolve alembic.ini relative to this file's location:
    # database.py lives at app/core/database.py
    # alembic.ini lives at the project root (two levels up)
    project_root = Path(__file__).resolve().parent.parent.parent
    alembic_ini = project_root / "alembic.ini"
    if not alembic_ini.exists():
        raise FileNotFoundError(f"alembic.ini not found at {alembic_ini}")
    alembic_cfg = Config(str(alembic_ini))
    command.upgrade(alembic_cfg, "head")
