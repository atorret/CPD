import os
import re

from data.connection_manager import pgsql_sql as sql

from data.connection_manager import ConnectionManager

_SCHEMA_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")


def require_safe_schema_name(schema: str) -> str:
    s = (schema or "").strip().lower()
    if not _SCHEMA_RE.match(s):
        raise ValueError(
            "Invalid schema name: start with a letter, then letters, digits, or underscores only."
        )
    return s


def normalize_schema_name(display_name: str) -> str:
    s = re.sub(r"\s+", "_", (display_name or "").strip().lower())
    s = re.sub(r"[^a-z0-9_]", "", s)
    if not s or s[0].isdigit():
        raise ValueError("Community name must start with a letter (a-z).")
    return require_safe_schema_name(s)


class SchemaManager:
    def __init__(self):
        self.cm = ConnectionManager()

    def create_community_schema(self, schema_name, include_sample_data=False):
        """
        Creates a new PostgreSQL schema and initializes tables, functions, and triggers.
        """
        safe = require_safe_schema_name(schema_name)
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                # Avoid Windows/libpq+psycopg2 choking on localized server text (e.g. Catalan/Spanish)
                try:
                    cur.execute("SET lc_messages TO 'C'")
                except Exception:
                    pass
                try:
                    cur.execute("SET client_encoding TO 'UTF8'")
                except Exception:
                    pass
                # 1. Create Schema (identifier is validated; still use SQL composable)
                cur.execute(
                    sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(
                        sql.Identifier(safe)
                    )
                )
                print(f"Schema '{safe}' created.")

                # 2. Set Search Path for this transaction
                cur.execute(
                    sql.SQL("SET search_path TO {}").format(sql.Identifier(safe))
                )
                
                # 3. Execute Basic Structure (basic/)
                self._run_sql_file(cur, "basic/ddl.sql")
                
                self._run_directory(cur, "basic/trg_functions")
                
                self._run_sql_file(cur, "basic/trg.sql")
                
                # 4. Execute Sample Data (sample/)
                if include_sample_data:
                    self._run_directory(cur, "sample")
                    print(f"Sample data populated from 'sample/'.")

                conn.commit()
                return True
        except UnicodeDecodeError as e:
            conn.rollback()
            raise RuntimeError(
                "Database driver could not decode text from PostgreSQL (often on Windows with "
                "non-English server messages). Set `lc_messages = 'C'` in postgresql.conf, restart the "
                "server, and try again."
            ) from e
        except Exception as e:
            conn.rollback()
            print(f"Error creating schema: {e}")
            raise e

    def list_available_communities(self):
        """
        Lists all schemas that have the 'sys_version' table.
        """
        try:
            conn = self.cm.get_connection()
            with conn.cursor() as cur:
                query = """
                    SELECT n.nspname AS schema_name 
                    FROM pg_catalog.pg_namespace n
                    WHERE n.nspname NOT IN ('information_schema', 'pg_catalog', 'public')
                    AND EXISTS (
                        SELECT 1 FROM information_schema.tables 
                        WHERE table_schema = n.nspname 
                        AND table_name = 'sys_version'
                    );
                """
                cur.execute(query)
                result = cur.fetchall()
                return [row[0] for row in result]
        except Exception as e:
            print(f"Error listing communities: {e}")
            return []
            
    def get_or_create_user(self, username):
        """Gets user ID or creates a new user."""
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s", (username,))
                res = cur.fetchone()
                if res:
                    return res[0]
                else:
                    cur.execute("INSERT INTO users (username, password_hash, role) VALUES (%s, 'mock_hash', 'User') RETURNING id", (username,))
                    new_id = cur.fetchone()[0]
                    conn.commit()
                    return new_id
        except Exception as e:
            conn.rollback()
            print(f"Error getting user: {e}")
            return None

    def add_log_entry(self, counter_id, user_id, value, proof_path=None):
        """Adds a log entry with rate limiting check."""
        import json
        from datetime import datetime, timedelta
        
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                # 1. Check Rate Limit
                cur.execute("SELECT config_json FROM counters WHERE id = %s", (counter_id,))
                config_row = cur.fetchone()
                if config_row and config_row[0]:
                    config = config_row[0] # psycopg2 handles JSON automatically
                    # If config is string (SQLite legacy or whatever), parse it. 
                    if isinstance(config, str):
                        config = json.loads(config)
                        
                    rate_limit = config.get("rate_limit_minutes", 0)
                    
                    if rate_limit > 0:
                        cur.execute("""
                            SELECT timestamp FROM log_entries 
                            WHERE counter_id = %s AND user_id = %s 
                            ORDER BY timestamp DESC LIMIT 1
                        """, (counter_id, user_id))
                        last_entry = cur.fetchone()
                        
                        if last_entry:
                            last_time = last_entry[0]
                            # Ensure last_time is datetime
                            if last_time:
                                diff = datetime.now() - last_time
                                if diff < timedelta(minutes=rate_limit):
                                    wait_time = rate_limit - int(diff.total_seconds() / 60)
                                    raise ValueError(f"Rate limited. Wait {wait_time}m.")

                # 2. Insert Entry
                # Default to 'valid' so counts update immediately.
                # Voting can be used to challenge/reject, or we can make this configurable later.
                cur.execute("""
                    INSERT INTO log_entries (counter_id, user_id, value, proof_path, status)
                    VALUES (%s, %s, %s, %s, 'valid')
                """, (counter_id, user_id, value, proof_path))
            conn.commit()
            return True
        except ValueError as ve:
             conn.rollback()
             print(f"Validation Error: {ve}")
             raise ve # Re-raise for UI to catch
        except Exception as e:
            conn.rollback()
            print(f"Error adding log: {e}")
            raise e

    def get_counters_with_totals(self, user_id=None):
        """Fetches counters with totals and current user rank using summary table."""
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                query = """
                WITH scores AS (
                    SELECT counter_id as cid, user_id as uid, total_value as score
                    FROM counter_summaries
                ),
                ranked AS (
                   SELECT cid, uid, score, RANK() OVER (PARTITION BY cid ORDER BY score DESC) as rnk
                   FROM scores
                )
                SELECT 
                    c.id, 
                    c.name,
                    c.type,
                    -- Total for community
                    COALESCE((SELECT SUM(total_value) FROM counter_summaries WHERE counter_id = c.id), 0) as total_count,
                    -- My contribution
                    COALESCE((SELECT total_value FROM counter_summaries WHERE counter_id = c.id AND user_id = %s), 0) as my_count,
                    -- My rank
                    COALESCE((SELECT rnk FROM ranked WHERE cid = c.id AND uid = %s), 0) as my_rank,
                    -- My Pending
                    COALESCE((SELECT SUM(value) FROM log_entries WHERE counter_id = c.id AND user_id = %s AND status = 'pending'), 0) as my_pending
                FROM counters c
                ORDER BY c.id
                """
                cur.execute(query, (user_id, user_id, user_id))
                return cur.fetchall()
        except Exception as e:
            print(f"Error fetching counters: {e}")
            return []

    def get_counter_leaderboard(self, counter_id):
        conn = self.cm.get_connection()
        try:
             with conn.cursor() as cur:
                 # Get all users and their sum for this counter - LEFT JOIN ensures 0s are included
                 # Returning u.id to identify current user
                 query = """
                     SELECT u.id, u.username, COALESCE(cs.total_value, 0) as total
                     FROM users u
                     LEFT JOIN counter_summaries cs ON u.id = cs.user_id AND cs.counter_id = %s
                     ORDER BY total DESC
                 """
                 cur.execute(query, (counter_id,))
                 return cur.fetchall()
        except Exception as e:
            print(f"Leaderboard error: {e}")
            return []

    def get_pending_validations(self, user_id):
        """Fetches pending entries that the user hasn't voted on yet."""
        conn = self.cm.get_connection()
        try:
             with conn.cursor() as cur:
                 query = """
                     SELECT l.id, c.name, u.username, l.value, l.proof_path
                     FROM log_entries l
                     JOIN counters c ON l.counter_id = c.id
                     JOIN users u ON l.user_id = u.id
                     WHERE l.status = 'pending'
                     AND l.user_id != %s -- Cannot vote on own entry
                     AND NOT EXISTS (
                         SELECT 1 FROM votes v 
                         WHERE v.log_entry_id = l.id AND v.user_id = %s
                     )
                     ORDER BY l.timestamp DESC
                 """
                 cur.execute(query, (user_id, user_id))
                 return cur.fetchall()
        except Exception as e:
            print(f"Pending validations error: {e}")
            return []

    def cast_vote(self, log_id, user_id, vote_value):
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO votes (log_entry_id, user_id, vote_value)
                    VALUES (%s, %s, %s)
                """, (log_id, user_id, vote_value))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Vote error: {e}")
            return False

    def get_counter_history(self, counter_id):
        conn = self.cm.get_connection()
        try:
             with conn.cursor() as cur:
                 query = """
                     SELECT u.username, l.value, l.timestamp
                     FROM log_entries l
                     JOIN users u ON l.user_id = u.id
                     WHERE l.counter_id = %s
                     ORDER BY l.timestamp ASC
                 """
                 cur.execute(query, (counter_id,))
                 return cur.fetchall()
        except Exception as e:
            print(f"History error: {e}")
            return []

    def get_counter_by_id(self, counter_id):
        """Fetches a single counter configuration."""
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id, name, type, config_json FROM counters WHERE id = %s", (counter_id,))
                return cur.fetchone()
        except Exception as e:
            print(f"Error fetching counter: {e}")
            return None

    def add_counter(self, name, c_type='int', config=None):
        """Adds a new counter to the community."""
        import json
        config_json = json.dumps(config) if config else '{}'
        
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO counters (name, type, config_json) VALUES (%s, %s, %s)", (name, c_type, config_json))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Error adding counter: {e}")
            raise e

    def update_counter(self, counter_id, name, c_type, config):
        """Updates a counter's details."""
        import json
        config_json = json.dumps(config) if config else '{}'
        
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE counters 
                    SET name = %s, type = %s, config_json = %s 
                    WHERE id = %s
                """, (name, c_type, config_json, counter_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Error updating counter: {e}")
            raise e

    def delete_counter(self, counter_id):
        """Deletes a counter."""
        conn = self.cm.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM counters WHERE id = %s", (counter_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Error deleting counter: {e}")
            raise e

    def _run_sql_file(self, cursor, relative_path):
        """Helper to read and execute SQL file."""
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sql_path = os.path.join(base_path, "postgresql", relative_path)
        
        if not os.path.exists(sql_path):
            print(f"Warning: SQL file not found: {sql_path}")
            return 

        with open(
            sql_path, "r", encoding="utf-8", errors="replace", newline=None
        ) as f:
            sql_content = f.read()
            cursor.execute(sql_content)

    def _run_directory(self, cursor, relative_dir):
        """Helper to execute all .sql files in a directory."""
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        dir_path = os.path.join(base_path, "postgresql", relative_dir)
        
        if not os.path.exists(dir_path):
            return 

        for filename in sorted(os.listdir(dir_path)):
            if filename.endswith(".sql"):
                self._run_sql_file(cursor, os.path.join(relative_dir, filename))
