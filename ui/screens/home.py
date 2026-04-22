from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.button import MDFillRoundFlatIconButton
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard
from kivy.metrics import dp
from kivy.app import App

from ui.app_theme import (
    BG_ROOT,
    SURFACE,
    ACCENT,
    MUTED,
    PAD_M,
    PAD_L,
    RADIUS_CARD,
    LIST_SP,
    style_appbar,
)
from ui.friendly_db_errors import show_db_error_dialog


class HomeScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_ROOT
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        toolbar = MDTopAppBar()
        style_appbar(toolbar, "Community Counters")
        layout.add_widget(toolbar)

        body_scroll = MDScrollView(
            bar_width=dp(4), bar_color=(*MUTED[:3], 0.35)
        )
        body = MDBoxLayout(
            orientation="vertical",
            padding=[PAD_L, PAD_M, PAD_L, PAD_M],
            spacing=dp(18),
            adaptive_height=True,
        )

        body.add_widget(
            MDLabel(
                text="Track together, stay light on the eyes.",
                theme_text_color="Custom",
                text_color=MUTED,
                font_style="Body1",
                halign="left",
            )
        )

        actions_row = MDBoxLayout(
            orientation="vertical", spacing=dp(12), adaptive_height=True
        )
        btn_join = MDFillRoundFlatIconButton(
            text="Join a community",
            icon="account-plus-outline",
            md_bg_color=(*ACCENT[:3], 0.2),
            theme_text_color="Custom",
            text_color=ACCENT,
            size_hint_x=1,
            font_size=dp(15),
            on_release=self.go_to_join,
        )
        btn_create = MDFillRoundFlatIconButton(
            text="Create new",
            icon="plus-circle-outline",
            size_hint_x=1,
            font_size=dp(15),
            on_release=self.go_to_create,
        )
        actions_row.add_widget(btn_join)
        actions_row.add_widget(btn_create)
        body.add_widget(actions_row)

        body.add_widget(
            MDLabel(
                text="My communities",
                font_style="H6",
                theme_text_color="Custom",
                text_color=(0.95, 0.95, 0.98, 1),
                size_hint_y=None,
                height=dp(36),
            )
        )

        self.list_host = MDBoxLayout(
            orientation="vertical", spacing=LIST_SP, adaptive_height=True
        )
        body.add_widget(self.list_host)
        self.empty_hint = MDLabel(
            text="No communities yet. Join one or create a new space to get started.",
            theme_text_color="Custom",
            text_color=MUTED,
            halign="left",
        )

        body_scroll.add_widget(body)
        layout.add_widget(body_scroll)
        self.add_widget(layout)

    def on_enter(self):
        self.refresh_communities()

    def refresh_communities(self):
        self.list_host.clear_widgets()
        self._hide_empty()
        from logic.config_manager import ConfigManager

        communities = ConfigManager().get_communities()
        if not communities:
            self.list_host.add_widget(self.empty_hint)
            return

        for comm in communities:
            card = MDCard(
                orientation="horizontal",
                padding=dp(16),
                spacing=dp(8),
                size_hint_y=None,
                height=dp(88),
                radius=[RADIUS_CARD, RADIUS_CARD, RADIUS_CARD, RADIUS_CARD],
                elevation=0,
                md_bg_color=SURFACE,
                ripple_behavior=True,
            )

            def _on_release(*_a, c=comm):
                self.open_community(c)

            card.bind(on_release=_on_release)

            col = MDBoxLayout(
                orientation="vertical",
                spacing=dp(4),
                adaptive_height=True,
                size_hint_x=1,
            )
            col.add_widget(
                MDLabel(
                    text=comm["name"],
                    font_style="H6",
                    size_hint_y=None,
                    height=dp(28),
                )
            )
            col.add_widget(
                MDLabel(
                    text=f"Schema · {comm['schema']}",
                    theme_text_color="Custom",
                    text_color=MUTED,
                    font_style="Body2",
                    size_hint_y=None,
                    height=dp(20),
                )
            )
            chevron = MDLabel(
                text="›",
                font_style="H4",
                theme_text_color="Custom",
                text_color=MUTED,
                size_hint_x=None,
                width=dp(28),
                halign="right",
            )
            card.add_widget(col)
            card.add_widget(chevron)
            self.list_host.add_widget(card)

    def _hide_empty(self):
        if self.empty_hint.parent is self.list_host:
            self.list_host.remove_widget(self.empty_hint)

    def go_to_join(self, _instance):
        App.get_running_app().root.current = "join"

    def go_to_create(self, _instance):
        App.get_running_app().root.current = "create"

    def open_community(self, community_data):
        print(f"Opening {community_data['name']}")
        app = App.get_running_app()
        app.active_community = community_data

        from data.connection_manager import ConnectionManager

        conn = community_data["connection"]
        if "sqlite" in str(conn.get("host", "")):
            raise Exception("SQLite not supported in Psycopg2 mode")

        try:
            cm = ConnectionManager()
            cm.initialize_from_details(
                conn, schema=community_data.get("schema")
            )
        except Exception as e:
            print(f"Error connecting: {e}")
            show_db_error_dialog(e)
            return

        app.root.current = "community_tabs"
