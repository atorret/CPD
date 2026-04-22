import re
from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from .config import get_settings

_engine: Engine | None = None

_SCHEMA_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
        )
    return _engine


@contextmanager
def connection() -> Generator[Connection, None, None]:
    eng = get_engine()
    with eng.connect() as conn:
        yield conn


def require_safe_schema_name(schema: str) -> str:
    s = (schema or "").strip().lower()
    if not _SCHEMA_RE.match(s):
        raise ValueError("Invalid schema name; use a letter first, then letters, digits, underscore.")
    return s


def set_search_path(conn: Connection, schema: str) -> None:
    s = require_safe_schema_name(schema)
    # Validated as a single SQL identifier; do not use untrusted input here
    conn.execute(text("SET search_path TO " + s))


def set_search_path_public_only(conn: Connection) -> None:
    conn.execute(text("SET search_path TO public"))


def init_app_tables() -> None:
    """Idempotent: auth + bookmark tables in public."""
    stmts = [
        """
        CREATE TABLE IF NOT EXISTS public.app_user (
            id SERIAL PRIMARY KEY,
            email VARCHAR(255) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.user_community (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES public.app_user(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            schema_name TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            UNIQUE (user_id, schema_name)
        )
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_user_community_user
        ON public.user_community (user_id)
        """,
    ]
    eng = get_engine()
    with eng.begin() as conn:
        for stmt in stmts:
            conn.execute(text(stmt))
