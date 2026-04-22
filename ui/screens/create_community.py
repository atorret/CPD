from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDFillRoundFlatButton
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView
from kivy.app import App
from kivy.metrics import dp

from data.connection_manager import ConnectionManager
from logic.schema_manager import SchemaManager, normalize_schema_name
from ui.app_theme import BG_ROOT, MUTED, PAD_M, SURFACE, style_appbar
from ui.friendly_db_errors import show_db_error_dialog


class CreateCommunityScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_ROOT
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        toolbar = MDTopAppBar()
        toolbar.left_action_items = [["arrow-left", lambda _x: self.go_back()]]
        style_appbar(toolbar, "New community")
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
                text="Creates a new schema and saves connection details for quick access later.",
                theme_text_color="Custom",
                text_color=MUTED,
            )
        )

        _tf = {
            "mode": "rectangle",
            "line_color_normal": MUTED,
            "fill_color_normal": SURFACE,
        }
        self.name_field = MDTextField(
            hint_text="Community name (becomes schema)", **_tf
        )
        self.db_host = MDTextField(hint_text="Host", text="localhost", **_tf)
        self.db_port = MDTextField(hint_text="Port", text="5432", input_filter="int", **_tf)
        self.db_name = MDTextField(hint_text="Database name", text="postgres", **_tf)
        self.db_user = MDTextField(hint_text="User", text="postgres", **_tf)
        self.db_pass = MDTextField(
            hint_text="Password", password=True, password_mask="•", **_tf
        )

        for w in (
            self.name_field,
            self.db_host,
            self.db_port,
            self.db_name,
            self.db_user,
            self.db_pass,
        ):
            content.add_widget(w)

        dev_layout = MDBoxLayout(orientation="horizontal", spacing=dp(12), adaptive_height=True)
        self.chk_dev = MDCheckbox(active=False, size_hint=(None, None), size=(dp(48), dp(48)))
        dev_layout.add_widget(self.chk_dev)
        dev_layout.add_widget(
            MDLabel(
                text="Seed sample data (dev)",
                theme_text_color="Custom",
                text_color=(0.92, 0.92, 0.95, 1),
                valign="center",
            )
        )
        content.add_widget(dev_layout)

        content.add_widget(
            MDFillRoundFlatButton(
                text="Create and open",
                size_hint_x=1,
                height=dp(48),
                on_release=self.create_community,
            )
        )

        self.status_label = MDLabel(
            text="",
            theme_text_color="Error",
            halign="center",
            size_hint_y=None,
            height=dp(28),
        )
        content.add_widget(self.status_label)
        scroll.add_widget(content)
        layout.add_widget(scroll)
        self.add_widget(layout)

    def go_back(self):
        App.get_running_app().root.current = "home"

    def create_community(self, instance):
        try:
            schema_name = normalize_schema_name(self.name_field.text)
        except ValueError as e:
            self.status_label.text = str(e)
            return
        host = self.db_host.text.strip()
        port = self.db_port.text.strip()
        dbname = self.db_name.text.strip()
        user = self.db_user.text.strip()
        password = self.db_pass.text.strip()

        if not all([schema_name, host, port, dbname, user, password]):
            self.status_label.text = "All fields are required."
            return

        print(f"Creating Schema: {schema_name} at {host}:{port}/{dbname}")
        conn_details = {
            "host": host,
            "port": port,
            "dbname": dbname,
            "user": user,
            "password": password,
        }

        try:
            cm = ConnectionManager()
            cm.initialize_from_details(conn_details, schema=None, echo=False)
            sm = SchemaManager()
            sm.create_community_schema(schema_name, include_sample_data=self.chk_dev.active)

            from logic.config_manager import ConfigManager
            ConfigManager().add_community(schema_name, conn_details, schema=schema_name)
            self.status_label.text = "All set. Opening…"
            print("Community Created!")

            app = App.get_running_app()
            app.active_community = {
                "name": schema_name,
                "schema": schema_name,
                "connection": conn_details,
            }
            app.root.current = "community_tabs"

        except Exception as e:
            self.status_label.text = ""
            print(f"Creation Error: {e}")
            show_db_error_dialog(e)
