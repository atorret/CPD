import json
import os

CONFIG_FILE = "user_communities.json"

class ConfigManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = object.__new__(cls)
            cls._instance.ensure_config_exists()
        return cls._instance

    def ensure_config_exists(self):
        if not os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"communities": []}, f)

    def get_communities(self):
        try:
            data = None
            for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
                try:
                    with open(CONFIG_FILE, "r", encoding=enc) as f:
                        data = json.load(f)
                    break
                except UnicodeDecodeError:
                    continue
            if data is None:
                return []
            return data.get("communities", [])
        except Exception as e:
            print(f"Error loading config: {e}")
            return []

    def add_community(self, name, connection_details, schema):
        """
        Adds a community to the list if it doesn't exist.
        connection_details: dict with host, port, dbname, user, password.
        """
        communities = self.get_communities()
        
        # Check for duplicates (by name for simplicity)
        for c in communities:
            if c["name"] == name:
                return # Already exists
        
        new_community = {
            "name": name,
            "schema": schema,
            "connection": connection_details
        }
        
        communities.append(new_community)
        self.save_communities(communities)

    def remove_community(self, name):
        """Removes a community by name."""
        communities = self.get_communities()
        communities = [c for c in communities if c["name"] != name]
        self.save_communities(communities)

    def save_communities(self, communities):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"communities": communities}, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config: {e}")
