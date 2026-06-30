"""Database engine and session helpers."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.utils.config import settings


def _normalize_database_url(database_url: str) -> str:
    """Return a SQLAlchemy 2.x compatible PostgreSQL URL.

    Supabase examples often use ``postgres://``; SQLAlchemy expects
    ``postgresql://`` or an explicit driver URL.
    """

    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg2://", 1)
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return database_url


def build_engine(database_url: str | None = None) -> Engine:
    url = _normalize_database_url(database_url or settings.database_url)
    if not url:
        raise RuntimeError(
            "DATABASE_URL is required to initialize the database engine."
        )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        future=True,
    )


engine: Engine | None = None
SessionLocal = sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
)


def configure_database(database_url: str | None = None) -> Engine:
    """Initialize or replace the process-wide engine/session binding."""

    global engine

    engine = build_engine(database_url)
    SessionLocal.configure(bind=engine)
    return engine


def get_engine() -> Engine:
    if engine is None:
        return configure_database()
    return engine


def get_db() -> Generator[Session, None, None]:
    """FastAPI-compatible database session dependency."""

    get_engine()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Transactional session context for services, jobs, and scripts."""

    get_engine()
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
