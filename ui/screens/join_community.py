from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDFillRoundFlatButton, MDRectangleFlatButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.list import OneLineListItem
from kivy.app import App
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.list import MDList

import psycopg2
from data.connection_manager import ConnectionManager
# from logic.schema_manager import SchemaManager # Not used for listing anymore
import traceback

class JoinCommunityScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dialog = None
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical")
        
        toolbar = MDTopAppBar(title="Join Community")
        toolbar.left_action_items = [["arrow-left", lambda x: self.go_back()]]
        layout.add_widget(toolbar)

        content = MDBoxLayout(orientation="vertical", padding="40dp", spacing="10dp", adaptive_height=True, pos_hint={"center_y": .6})
        
        # Database Details
        self.db_host = MDTextField(hint_text="Host IP", text="localhost", mode="rectangle")
        self.db_port = MDTextField(hint_text="Port", text="5432", mode="rectangle")
        self.db_name = MDTextField(hint_text="Database Name", text="postgres", mode="rectangle")
        self.db_user = MDTextField(hint_text="User", text="postgres", mode="rectangle")
        self.db_pass = MDTextField(hint_text="Password", password=True, mode="rectangle")
        
        content.add_widget(self.db_host)
        content.add_widget(self.db_port)
        content.add_widget(self.db_name)
        content.add_widget(self.db_user)
        content.add_widget(self.db_pass)
        
        btn_connect = MDRectangleFlatButton(
            text="1. Connect to Database",
            pos_hint={"center_x": .5},
            on_release=self.connect_and_list
        )
        content.add_widget(btn_connect)
        
        self.selected_schema_field = MDTextField(hint_text="Select Schema (Community)", mode="rectangle", readonly=True)
        content.add_widget(self.selected_schema_field)
        
        btn_join = MDFillRoundFlatButton(
            text="2. Join Selected Community",
            pos_hint={"center_x": .5},
            on_release=self.join_community
        )
        content.add_widget(btn_join)
        
        self.status_label = MDTextField(text="Status: Idle", disabled=True)
        content.add_widget(self.status_label)
        
        layout.add_widget(content)
        layout.add_widget(MDBoxLayout())
        
        self.add_widget(layout)

    def go_back(self):
        App.get_running_app().root.current = 'home'

    def connect_and_list(self, instance):
        try:
            print("DEBUG: Getting fields...")
            host = self.db_host.text.strip()
            port = self.db_port.text.strip()
            dbname = self.db_name.text.strip()
            user = self.db_user.text.strip()
            password = self.db_pass.text.strip()
            
            if not all([host, port, dbname, user, password]):
                self.status_label.text = "Error: Fill all DB fields."
                return

            print("DEBUG: Connecting with psycopg2...")
            self.status_label.text = "Connecting..."
            
            # Standard psycopg2 connection
            conn = psycopg2.connect(
                host=host,
                port=port,
                dbname=dbname,
                user=user,
                password=password
            )
            
            print("DEBUG: Connected. Fetching schemas...")
            self.status_label.text = "Connected! Fetching schemas..."
            
            cur = conn.cursor()
            # Query to list all schemas except system ones
            cur.execute("""
                SELECT schema_name 
                FROM information_schema.schemata 
                WHERE schema_name NOT IN ('information_schema', 'public', 'pg_catalog', 'pg_toast') 
                AND schema_name NOT LIKE 'pg_temp_%' 
                AND schema_name NOT LIKE 'pg_toast_temp_%';
            """)
            
            rows = cur.fetchall()
            schemas = [row[0] for row in rows]
            
            cur.close()
            conn.close()
            
            print(f"DEBUG: Schemas fetched: {schemas}")
            
            if schemas:
                self.show_schema_dialog(schemas)
            else:
                self.status_label.text = "No custom schemas found."
            
        except Exception as e:
            traceback.print_exc()
            self.status_label.text = f"Connection Error: {e}"
            print(f"FAILED: {e}")

    def show_schema_dialog(self, schemas):
        if not schemas:
            self.status_label.text = "No valid communities found."
            return
            
        # Use custom content to avoid MDDialog 'items' crash (KivyMD bug)
        content = MDBoxLayout(orientation="vertical", adaptive_height=True, padding="10dp")
        scroll = MDScrollView(size_hint_y=None, height="300dp")
        list_view = MDList()
        
        for s in schemas:
            item = OneLineListItem(text=s, on_release=lambda x: self.set_schema(x.text))
            list_view.add_widget(item)
            
        scroll.add_widget(list_view)
        content.add_widget(scroll)
        
        self.dialog = MDDialog(
            title="Choose Community",
            type="custom",
            content_cls=content
        )
        self.dialog.open()

    def set_schema(self, schema_name):
        self.selected_schema_field.text = schema_name
        self.dialog.dismiss()

    def join_community(self, instance):
        schema_name = self.selected_schema_field.text
        if not schema_name:
            self.status_label.text = "Error: No community selected."
            return
            
        print(f"Joining {schema_name}...")
        
        try:
            # Construct URI
            user = self.db_user.text.strip()
            password = self.db_pass.text.strip()
            host = self.db_host.text.strip()
            port = self.db_port.text.strip()
            dbname = self.db_name.text.strip()
            
            # URI format: postgresql://user:password@host:port/dbname
            uri = f"postgresql://{user}:{password}@{host}:{port}/{dbname}"
            
            # Save to Config
            from logic.config_manager import ConfigManager
            
            conn_details = {
                "host": host,
                "port": port,
                "dbname": dbname,
                "user": user,
                "password": password
            }
            
            ConfigManager().add_community(schema_name, conn_details, schema=schema_name)

            # Initialize DB Connection NOW so Dashboard can use it
            from data.connection_manager import ConnectionManager
            ConnectionManager().initialize_db(uri, schema=schema_name)

            # Auto-Open
            app = App.get_running_app()
            app.active_community = {
                "name": schema_name,
                "schema": schema_name,
                "connection": conn_details
            }
            app.root.current = 'community_tabs'
            
        except Exception as e:
            traceback.print_exc()
            self.status_label.text = f"Join Error: {e}"
            print(f"Join Failed: {e}")
