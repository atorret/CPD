import psycopg2
from urllib.parse import urlparse

class ConnectionManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = object.__new__(cls)
            cls._instance.connection = None
            cls._instance.conn_params = None
        return cls._instance

    def initialize_db(self, connection_string, schema=None, echo=False):
        """
        Initializes the database connection using psycopg2.
        Parses the SQLAlchemy-style URI to psycopg2 params.
        """
        # Parse URI: postgresql://user:password@host:port/dbname
        if "postgresql" not in connection_string:
             raise Exception("Only PostgreSQL is supported in this mode.")

        # Basic parsing (stripping prefix if needed, though urlparse handles schemes)
        # Using urlparse for robust parsing
        result = urlparse(connection_string)
        username = result.username
        password = result.password
        database = result.path[1:]
        hostname = result.hostname
        port = result.port
        
        try:
            # Close existing if open
            if self.connection and not self.connection.closed:
                self.connection.close()

            self.connection = psycopg2.connect(
                database=database,
                user=username,
                password=password,
                host=hostname,
                port=port
            )
            # We want manual commit control usually, but let's default to False (transaction blocks)
            self.connection.autocommit = False 
            
            if schema:
                with self.connection.cursor() as cur:
                    cur.execute(f"SET search_path TO {schema}")
                self.connection.commit()
                
        except Exception as e:
            print(f"ERROR: Failed to connect to DB: {e}")
            raise e
            
    def get_connection(self):
        """Returns the raw psycopg2 connection object."""
        if not self.connection or self.connection.closed:
             # Try to reconnect if params were saved? 
             # For now, just raise.
            raise Exception("Database not initialized or connection closed. Call initialize_db() first.")
        return self.connection
    
    def close(self):
        if self.connection and not self.connection.closed:
            self.connection.close()
