from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDFillRoundFlatButton
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.label import MDLabel
from kivy.app import App

from data.connection_manager import ConnectionManager
from logic.schema_manager import SchemaManager

class CreateCommunityScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical")
        
        toolbar = MDTopAppBar(title="Create Community")
        toolbar.left_action_items = [["arrow-left", lambda x: self.go_back()]]
        layout.add_widget(toolbar)

        # Form content
        content = MDBoxLayout(orientation="vertical", padding="30dp", spacing="10dp", adaptive_height=True, pos_hint={"center_y": .6})
        
        self.name_field = MDTextField(hint_text="Community Name (Schema)", mode="rectangle")
        
        # Connection Details
        self.db_host = MDTextField(hint_text="Host IP", text="localhost", mode="rectangle")
        self.db_port = MDTextField(hint_text="Port", text="5432", mode="rectangle")
        self.db_name = MDTextField(hint_text="Database Name", text="postgres", mode="rectangle")
        self.db_user = MDTextField(hint_text="User", text="postgres", mode="rectangle")
        self.db_pass = MDTextField(hint_text="Password", password=True, mode="rectangle")

        # Dev Options
        dev_layout = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        self.chk_dev = MDCheckbox(active=False, size_hint=(None, None), size=("48dp", "48dp"))
        dev_layout.add_widget(self.chk_dev)
        dev_layout.add_widget(MDLabel(text="Dev Mode (Seed Sample Data)"))
        
        content.add_widget(self.name_field)
        content.add_widget(self.db_host)
        content.add_widget(self.db_port)
        content.add_widget(self.db_name)
        content.add_widget(self.db_user)
        content.add_widget(self.db_pass)
        content.add_widget(dev_layout)
        
        btn_create = MDFillRoundFlatButton(
            text="Create & Initialize",
            pos_hint={"center_x": .5},
            on_release=self.create_community
        )
        content.add_widget(btn_create)
        
        self.status_label = MDLabel(text="", theme_text_color="Error", halign="center")
        content.add_widget(self.status_label)
        
        layout.add_widget(content)
        layout.add_widget(MDBoxLayout()) 
        
        self.add_widget(layout)

    def go_back(self):
        App.get_running_app().root.current = 'home'

    def create_community(self, instance):
        schema_name = self.name_field.text.strip().replace(" ", "_").lower()
        
        # Construct Connection String
        host = self.db_host.text.strip()
        port = self.db_port.text.strip()
        dbname = self.db_name.text.strip()
        user = self.db_user.text.strip()
        password = self.db_pass.text.strip()
        
        if not all([schema_name, host, port, dbname, user, password]):
            self.status_label.text = "All fields are required."
            return

        # URL format: postgresql://user:password@host:port/dbname
        conn_string = f"postgresql://{user}:{password}@{host}:{port}/{dbname}"

        print(f"Creating Schema: {schema_name} at {host}:{port}/{dbname}")
        
        try:
            # 1. Initialize Connection
            cm = ConnectionManager()
            cm.initialize_db(conn_string, echo=False)
            
            # 2. Create Schema
            sm = SchemaManager()
            sm.create_community_schema(schema_name, include_sample_data=self.chk_dev.active)
            
            # 3. Save to Config
            from logic.config_manager import ConfigManager
            
            conn_details = {
                "host": host,
                "port": port,
                "dbname": dbname,
                "user": user,
                "password": password
            }
            
            ConfigManager().add_community(schema_name, conn_details, schema=schema_name)
            
            self.status_label.text = "Success! Metadata created."
            print("Community Created!")
            
            # 4. Auto-Open (Navigate to Community View)
            app = App.get_running_app()
            app.active_community = {
                "name": schema_name,
                "schema": schema_name,
                "connection": conn_details
            }
            app.root.current = 'community_tabs'
            
        except Exception as e:
            self.status_label.text = f"Error: {str(e)}"
            print(f"Creation Error: {e}")
