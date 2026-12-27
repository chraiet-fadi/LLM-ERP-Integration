"""Database connection management.

Supports SQLite out of the box and any SQLAlchemy-compatible URL (for example
PostgreSQL) through the ``DATABASE_URL`` environment variable.
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pandas as pd
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import settings
from database.models import Base

logger = logging.getLogger(__name__)

_engines: dict[str, Engine] = {}
_session_factories: dict[str, sessionmaker] = {}


def _prepare_sqlite(url: str) -> None:
    if not url.startswith("sqlite:///"):
        return
    raw_path = url.replace("sqlite:///", "", 1)
    if raw_path in {":memory:", ""} or raw_path.startswith("file:"):
        return
    Path(raw_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def get_engine(url: str | None = None, echo: bool = False) -> Engine:
    """Return a cached SQLAlchemy engine for the given (or configured) URL."""
    target = url or settings.database_url
    if target in _engines:
        return _engines[target]

    settings.ensure_dirs()
    if target.startswith("sqlite"):
        _prepare_sqlite(target)
        engine = create_engine(
            target,
            future=True,
            echo=echo,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _connection_record):  # pragma: no cover - driver hook
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    else:
        engine = create_engine(target, future=True, echo=echo, pool_pre_ping=True)

    _engines[target] = engine
    logger.info("Created database engine for %s", _mask_url(target))
    return engine


def _mask_url(url: str) -> str:
    if "@" in url and "://" in url:
        scheme, rest = url.split("://", 1)
        credentials, host = rest.split("@", 1)
        user = credentials.split(":", 1)[0]
        return f"{scheme}://{user}:***@{host}"
    return url


def get_session_factory(engine: Engine | None = None) -> sessionmaker:
    eng = engine or get_engine()
    key = str(eng.url)
    if key not in _session_factories:
        _session_factories[key] = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False, future=True)
    return _session_factories[key]


def create_session(engine: Engine | None = None) -> Session:
    return get_session_factory(engine)()


@contextmanager
def session_scope(engine: Engine | None = None) -> Iterator[Session]:
    """Transactional scope: commit on success, rollback on error."""
    session = create_session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db(engine: Engine | None = None) -> Engine:
    """Create all tables if they do not exist."""
    eng = engine or get_engine()
    Base.metadata.create_all(bind=eng)
    return eng


def drop_db(engine: Engine | None = None) -> None:
    eng = engine or get_engine()
    Base.metadata.drop_all(bind=eng)


def get_table_names(engine: Engine | None = None) -> list[str]:
    eng = engine or get_engine()
    return sorted(inspect(eng).get_table_names())


def read_sql(query: str, params: dict | None = None, engine: Engine | None = None) -> pd.DataFrame:
    """Execute a read-only parameterised SQL query and return a DataFrame."""
    eng = engine or get_engine()
    with eng.connect() as conn:
        return pd.read_sql(text(query), conn, params=params or {})


def scalar(query: str, params: dict | None = None, engine: Engine | None = None):
    eng = engine or get_engine()
    with eng.connect() as conn:
        return conn.execute(text(query), params or {}).scalar()


def dispose_engines() -> None:
    """Dispose all cached engines (used by tests and database resets)."""
    for engine in _engines.values():
        engine.dispose()
    _engines.clear()
    _session_factories.clear()
