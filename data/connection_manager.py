import os
import sys
from urllib.parse import unquote, urlparse

# Prefer Psycopg 3: fixes Windows + libpq UnicodeDecodeError on localized error text.
# Falls back to psycopg2 if not installed.
try:
    from psycopg import connect as _pg3_connect
    from psycopg import sql as pgsql_sql

    PSYCOPG_VERSION = 3
except ImportError:  # pragma: no cover
    _pg3_connect = None
    import psycopg2
    from psycopg2 import sql as pgsql_sql

    PSYCOPG_VERSION = 2


def _merge_pg_options(explicit: str | None) -> str:
    """Startup options: UTF-8 and English messages to avoid libpq encoding issues on Windows."""
    s = (explicit or "").strip()
    sl = s.lower()
    if "lc_messages" not in sl:
        s = f"{s} -c lc_messages=C".strip()
    sl = s.lower()
    if "client_encoding" not in sl:
        s = f"{s} -c client_encoding=UTF8".strip()
    return s


def connect_postgresql(
    host,
    port,
    user,
    password,
    dbname,
    *,
    autocommit: bool = False,
):
    """
    One PostgreSQL connection using Psycopg 3 if available, else Psycopg 2
    (with WIN1252 workarounds on Windows for v2 only).
    """
    port = int(port) if not isinstance(port, int) else port
    opts = _merge_pg_options(None)

    if PSYCOPG_VERSION == 3 and _pg3_connect is not None:
        return _pg3_connect(
            host=host,
            port=port,
            user=user,
            password=password,
            dbname=dbname,
            autocommit=autocommit,
            options=opts,
        )

    return ConnectionManager._psycopg2_connect(
        host=host,
        port=port,
        user=user,
        password=password,
        dbname=dbname,
        client_encoding="UTF8",
        options=opts,
    )


class ConnectionManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = object.__new__(cls)
            cls._instance.connection = None
            cls._instance.conn_params = None
        return cls._instance

    @staticmethod
    def _port_value(port):
        if port is None:
            return 5432
        if isinstance(port, int):
            return port
        return int(str(port).strip())

    @staticmethod
    def _psycopg2_connect(**kwargs):
        """Windows + psycopg2: legacy workarounds; prefer Psycopg 3 (see connect_postgresql)."""
        import psycopg2  # local import so Psycopg-3-only installs can skip the wheel

        kw = dict(kwargs)
        kw["options"] = _merge_pg_options(kw.get("options"))

        if sys.platform != "win32":
            ce = kw.pop("client_encoding", "UTF8")
            return psycopg2.connect(client_encoding=ce, **kw)

        kw.pop("client_encoding", None)
        old = os.environ.get("PGCLIENTENCODING")
        os.environ["PGCLIENTENCODING"] = "WIN1252"
        try:
            conn = psycopg2.connect(**kw)
        except Exception:
            if old is not None:
                os.environ["PGCLIENTENCODING"] = old
            else:
                os.environ.pop("PGCLIENTENCODING", None)
            raise
        if old is not None:
            os.environ["PGCLIENTENCODING"] = old
        else:
            os.environ.pop("PGCLIENTENCODING", None)
        try:
            conn.set_client_encoding("UTF8")
        except Exception:
            try:
                with conn.cursor() as cur:
                    cur.execute("SET client_encoding TO 'UTF8'")
            except Exception:
                pass
        return conn

    def initialize_from_details(self, details, schema=None, echo=False):
        required = ("host", "port", "dbname", "user", "password")
        for k in required:
            if k not in details:
                raise ValueError(f"Missing connection field: {k}")

        def _as_text(v):
            if v is None:
                return None
            if isinstance(v, bytes):
                return v.decode("utf-8", errors="replace")
            return str(v)

        try:
            if self.connection and not self.connection.closed:
                self.connection.close()

            user = _as_text(details["user"])
            password = _as_text(details["password"])

            self.connection = connect_postgresql(
                host=str(details["host"]).strip(),
                port=self._port_value(details["port"]),
                user=user,
                password=password,
                dbname=str(details["dbname"]).strip(),
                autocommit=False,
            )

            self.conn_params = dict(details)
            self.connection.autocommit = False
            if schema:
                with self.connection.cursor() as cur:
                    cur.execute(
                        pgsql_sql.SQL("SET search_path TO {}").format(
                            pgsql_sql.Identifier(schema)
                        )
                    )
                self.connection.commit()
        except UnicodeDecodeError as e:
            if PSYCOPG_VERSION == 2:
                print(f"ERROR: Failed to connect to DB (encoding): {e!r}")
                raise RuntimeError(
                    "PostgreSQL client could not decode a message. Install the Psycopg 3 driver: "
                    "pip install 'psycopg[binary]'  (or set lc_messages = 'C' in postgresql.conf)."
                ) from e
            raise
        except Exception as e:
            print(f"ERROR: Failed to connect to DB: {e}")
            raise

    def initialize_db(self, connection_string, schema=None, echo=False):
        if "postgresql" not in str(connection_string):
            raise Exception("Only PostgreSQL is supported in this mode.")
        result = urlparse(str(connection_string))
        username = unquote(result.username) if result.username else None
        password = unquote(result.password) if result.password else None
        database = unquote(result.path[1:]) if result.path and len(result.path) > 1 else None
        hostname = result.hostname
        port = self._port_value(result.port)

        try:
            if self.connection and not self.connection.closed:
                self.connection.close()

            if PSYCOPG_VERSION == 3:
                self.connection = connect_postgresql(
                    host=hostname,
                    port=port,
                    user=username,
                    password=password,
                    dbname=database or "",
                    autocommit=False,
                )
            else:
                self.connection = self._psycopg2_connect(
                    database=database,
                    user=username,
                    password=password,
                    host=hostname,
                    port=port,
                    client_encoding="UTF8",
                )
            self.connection.autocommit = False

            if schema:
                with self.connection.cursor() as cur:
                    cur.execute(
                        pgsql_sql.SQL("SET search_path TO {}").format(
                            pgsql_sql.Identifier(schema)
                        )
                    )
                self.connection.commit()

        except Exception as e:
            print(f"ERROR: Failed to connect to DB: {e}")
            raise e

    def get_connection(self):
        """Open PostgreSQL connection (Psycopg 3 or 2)."""
        if not self.connection or self.connection.closed:
            raise Exception(
                "Database not initialized or connection closed. Call initialize_db() first."
            )
        return self.connection

    def close(self):
        if self.connection and not self.connection.closed:
            self.connection.close()
