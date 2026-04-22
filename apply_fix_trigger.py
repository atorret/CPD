from logic.schema_manager import SchemaManager

def apply():
    sm = SchemaManager()
    # Correct signature: initialize_db(connection_string)
    sm.cm.initialize_db("postgresql://postgres:admin@localhost:5432/social_counters")
    conn = sm.cm.get_connection()
    try:
        with conn.cursor() as cur:
             # Apply to current schemas
             # Or just apply to social_counters? Function is schema-bound if installed in schema.
             # SchemaManager installs in 'community_name' schema.
             schemas = sm.list_available_communities()
             for schema in schemas:
                 print(f"Updating function in {schema}")
                 cur.execute(f"SET search_path TO {schema}")
                 sm._run_sql_file(cur, "basic/trg_functions/update_counter_summary.sql")
        conn.commit()
        print("Done.")
    except Exception as e:
        conn.rollback()
        print(e)
if __name__ == "__main__":
    apply()
