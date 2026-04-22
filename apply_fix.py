import psycopg2
from data.connection_manager import ConnectionManager
import os
import sys

# Add current dir to path to find data/logic modules
sys.path.append(os.getcwd())

def apply_fix():
    print("Connecting...")
    cm = ConnectionManager()
    # Try to connect with expected defaults or whatever was working
    try:
        cm.initialize_db('localhost', '5432', 'social_counters', 'postgres', 'admin')
    except:
        print("Initialization failed, trying default...")

    
    conn = None
    if not cm.connection:
         import psycopg2
         import json
         
         config_file = "user_communities.json"
         if os.path.exists(config_file):
             try:
                 with open(config_file, 'r') as f:
                     data = json.load(f)
                     
                 # Try the first community's connection logic
                 # Assuming all communities share the same DB host/user, just different schemas?
                 # Or maybe distinct DBs. We'll pick the first one to establish 'a' connection.
                 if data.get("communities"):
                     comm = data["communities"][0]
                     creds = comm.get("connection", {})
                     
                     # Construct DSN or kwargs
                     # Creds might be a URI string or dict? ConfigManager adds dict.
                     
                     if isinstance(creds, dict): 
                         conn = psycopg2.connect(
                             host=creds.get('host', 'localhost'),
                             port=creds.get('port', '5432'),
                             user=creds.get('user', 'postgres'),
                             password=creds.get('password', ''),
                             dbname=creds.get('dbname', 'postgres') # Login to default if unsure
                         )
                     elif isinstance(creds, str):
                         conn = psycopg2.connect(creds)
                         
             except Exception as e:
                 print(f"Failed to load from config: {e}")
                 
    if not conn and not cm.connection:
         print("Could not find credentials. Please run the app and ensure a community is configured.")
         return

    if not conn:
        conn = cm.get_connection()
    try:
        cur = conn.cursor()
        
        from logic.schema_manager import SchemaManager
        sm = SchemaManager()
        communities = sm.list_available_communities()
        print(f"Found communities: {communities}")
        
        sql_path = "postgresql/fixes/01_prevent_negative.sql"
        if not os.path.exists(sql_path):
             print(f"SQL file not found: {sql_path}")
             return

        with open(sql_path, 'r') as f:
            sql = f.read()

        for schema in communities:
            print(f"Applying fix to schema: {schema}")
            try:
                cur.execute(f"SET search_path TO {schema}")
                cur.execute(sql)
                conn.commit()
                print(f"Applied to {schema}")
            except Exception as sch_err:
                print(f"Failed for {schema}: {sch_err}")
                conn.rollback()
            
    except Exception as e:
        print(f"Global Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    apply_fix()
