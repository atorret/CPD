from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDFillRoundFlatButton, MDTextButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.list import OneLineListItem
from kivymd.uix.label import MDLabel
from kivy.app import App
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.list import MDList
from kivy.metrics import dp
import traceback

from data.connection_manager import ConnectionManager, connect_postgresql
from ui.app_theme import BG_ROOT, MUTED, PAD_M, SURFACE, style_appbar
from ui.friendly_db_errors import show_db_error_dialog

class JoinCommunityScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_ROOT
        self.dialog = None
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        toolbar = MDTopAppBar()
        toolbar.left_action_items = [["arrow-left", lambda _x: self.go_back()]]
        style_appbar(toolbar, "Join community")
        layout.add_widget(toolbar)

        scroll = MDScrollView(
            bar_width=dp(3), bar_color=(*MUTED[:3], 0.28), do_scroll_x=False
        )
        content = MDBoxLayout(
            orientation="vertical",
            padding=[PAD_M, dp(20), PAD_M, dp(28)],
            spacing=dp(14),
            adaptive_height=True,
        )
        content.add_widget(
            MDLabel(
                text="Connect, pick a schema, and save it to your list.",
                theme_text_color="Custom",
                text_color=MUTED,
                size_hint_y=None,
                height=dp(44),
            )
        )
        _tf_kw = {
            "mode": "rectangle",
            "line_color_normal": MUTED,
            "fill_color_normal": SURFACE,
        }
        self.db_host = MDTextField(hint_text="Host", text="localhost", **_tf_kw)
        self.db_port = MDTextField(hint_text="Port", text="5432", input_filter="int", **_tf_kw)
        self.db_name = MDTextField(hint_text="Database name", text="postgres", **_tf_kw)
        self.db_user = MDTextField(hint_text="User", text="postgres", **_tf_kw)
        self.db_pass = MDTextField(
            hint_text="Password", password=True, password_mask="•", **_tf_kw
        )
        for w in (
            self.db_host,
            self.db_port,
            self.db_name,
            self.db_user,
            self.db_pass,
        ):
            content.add_widget(w)

        btn_connect = MDTextButton(
            text="1 · Connect and list schemas",
            pos_hint={"center_x": 0.5},
            size_hint_x=1,
            on_release=self.connect_and_list,
        )
        content.add_widget(btn_connect)

        self.selected_schema_field = MDTextField(
            hint_text="Selected community (schema)",
            mode="rectangle",
            readonly=True,
            fill_color_normal=SURFACE,
        )
        content.add_widget(self.selected_schema_field)

        btn_join = MDFillRoundFlatButton(
            text="2 · Save community",
            size_hint_x=1,
            height=dp(48),
            on_release=self.join_community,
        )
        content.add_widget(btn_join)

        self.status_label = MDLabel(
            text="Status · Ready",
            theme_text_color="Custom",
            text_color=MUTED,
            size_hint_y=None,
            height=dp(32),
        )
        content.add_widget(self.status_label)
        scroll.add_widget(content)
        layout.add_widget(scroll)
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

            print("DEBUG: Connecting to PostgreSQL...")
            self.status_label.text = "Connecting..."

            conn = connect_postgresql(
                host=host,
                port=int(port) if not isinstance(port, int) else port,
                user=user,
                password=password,
                dbname=dbname,
                autocommit=True,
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
            self.status_label.text = ""
            show_db_error_dialog(e)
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
            item = OneLineListItem(
                text=s,
                on_release=lambda *_a, schema=s: self.set_schema(schema),
            )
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
            user = self.db_user.text.strip()
            password = self.db_pass.text.strip()
            host = self.db_host.text.strip()
            port = self.db_port.text.strip()
            dbname = self.db_name.text.strip()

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

            from data.connection_manager import ConnectionManager
            ConnectionManager().initialize_from_details(
                conn_details, schema=schema_name
            )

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
            self.status_label.text = ""
            show_db_error_dialog(e)
            print(f"Join Failed: {e}")
