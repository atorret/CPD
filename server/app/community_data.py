import os

from sqlalchemy import text
from sqlalchemy.engine import Connection

from .db import require_safe_schema_name, set_search_path, set_search_path_public_only
from .repo_paths import postgresql_dir


def run_sql_file(conn: Connection, relative_path: str) -> None:
    base = postgresql_dir()
    sql_path = base / relative_path
    if not sql_path.is_file():
        return
    sql_content = sql_path.read_text(encoding="utf-8")
    if not sql_content.strip():
        return
    conn.execute(text(sql_content))


def run_sql_dir(conn: Connection, relative_dir: str) -> None:
    d = postgresql_dir() / relative_dir
    if not d.is_dir():
        return
    for name in sorted(os.listdir(d)):
        if name.endswith(".sql"):
            run_sql_file(conn, f"{relative_dir}/{name}")


def create_community_schema(conn: Connection, schema: str, include_sample: bool) -> None:
    s = require_safe_schema_name(schema)
    set_search_path_public_only(conn)
    conn.execute(text("CREATE SCHEMA IF NOT EXISTS " + s))
    conn.execute(text("SET search_path TO " + s))
    run_sql_file(conn, "basic/ddl.sql")
    run_sql_dir(conn, "basic/trg_functions")
    run_sql_file(conn, "basic/trg.sql")
    if include_sample:
        run_sql_dir(conn, "sample")


def list_community_schemas_in_db(conn: Connection) -> list[str]:
    set_search_path_public_only(conn)
    q = text(
        """
        SELECT n.nspname
        FROM pg_namespace n
        WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'public')
        AND n.nspname !~ '^pg_(toast_)?temp'
        AND EXISTS (
            SELECT 1
            FROM information_schema.tables t
            WHERE t.table_schema = n.nspname
            AND t.table_name = 'sys_version'
        )
        ORDER BY 1
        """
    )
    return [str(r[0]) for r in conn.execute(q).fetchall()]


def user_has_bookmark(conn: Connection, user_id: int, schema: str) -> bool:
    s = require_safe_schema_name(schema)
    set_search_path_public_only(conn)
    row = conn.execute(
        text(
            "SELECT 1 FROM public.user_community WHERE user_id = :u AND schema_name = :s"
        ),
        {"u": user_id, "s": s},
    ).fetchone()
    return row is not None


def set_schema_ctx(conn: Connection, schema: str) -> str:
    s = require_safe_schema_name(schema)
    set_search_path(conn, s)
    return s


def get_or_create_user_id(conn: Connection, email: str) -> int:
    if not (email or "").strip():
        raise ValueError("email required")
    # Community schema users.username is VARCHAR(50) in legacy DDL
    u = (email or "").strip()[:50]
    cur = conn.execute(
        text("SELECT id FROM users WHERE username = :u"),
        {"u": u},
    )
    row = cur.fetchone()
    if row:
        return int(row[0])
    out = conn.execute(
        text(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (:u, 'app_user', 'User')
            RETURNING id
            """
        ),
        {"u": u},
    )
    r = out.fetchone()
    if not r:
        raise RuntimeError("failed to create user")
    return int(r[0])


def get_counters_with_totals(conn: Connection, user_id: int) -> list[tuple]:
    q = text(
        """
        WITH scores AS (
            SELECT counter_id AS cid, user_id AS uid, total_value AS score
            FROM counter_summaries
        ),
        ranked AS (
            SELECT cid, uid, score,
                   RANK() OVER (PARTITION BY cid ORDER BY score DESC) AS rnk
            FROM scores
        )
        SELECT
            c.id,
            c.name,
            c.type,
            COALESCE((
                SELECT SUM(total_value) FROM counter_summaries WHERE counter_id = c.id
            ), 0) AS total_count,
            COALESCE((
                SELECT total_value FROM counter_summaries
                WHERE counter_id = c.id AND user_id = :uid
            ), 0) AS my_count,
            COALESCE((
                SELECT rnk FROM ranked WHERE cid = c.id AND uid = :uid
            ), 0) AS my_rank,
            COALESCE((
                SELECT SUM(value) FROM log_entries
                WHERE counter_id = c.id AND user_id = :uid AND status = 'pending'
            ), 0) AS my_pending
        FROM counters c
        ORDER BY c.id
        """
    )
    return list(conn.execute(q, {"uid": user_id}).fetchall())
