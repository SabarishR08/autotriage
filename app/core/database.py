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

# SQLite connection arguments — disable the same-thread check for FastAPI thread pools
SQLITE_CONNECT_ARGS = {"check_same_thread": False}

# Postgres/production connection pool configuration constants
# POOL_PRE_PING: issue a lightweight SELECT 1 before handing a connection to detect drops
POOL_PRE_PING = True
# POOL_SIZE: steady-state number of open connections maintained in the pool
POOL_SIZE = 10
# MAX_OVERFLOW: maximum additional connections permitted under burst load
MAX_OVERFLOW = 20
# POOL_RECYCLE: force-recycle connections older than 30 minutes (1800 seconds)
POOL_RECYCLE = 1800

# Sessionmaker configuration defaults
SESSION_AUTOCOMMIT = False
SESSION_AUTOFLUSH = False

_is_sqlite = "sqlite" in settings.DATABASE_URL

if _is_sqlite:
    # SQLite: disable the same-thread check so FastAPI's thread pool works,
    # use a StaticPool replacement in tests (conftest overrides the dependency).
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=SQLITE_CONNECT_ARGS,
    )
else:
    # Postgres (and other production DBs): tune the connection pool.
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
    from alembic import command
    from alembic.config import Config

    # Resolve alembic.ini relative to this file's location:
    # database.py lives at app/core/database.py
    # alembic.ini lives at the project root (two levels up)
    project_root = Path(__file__).resolve().parent.parent.parent
    alembic_cfg_path = project_root / "alembic.ini"
    alembic_cfg = Config(str(alembic_cfg_path))
    command.upgrade(alembic_cfg, "head")
