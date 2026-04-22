from kivymd.uix.screen import MDScreen
from kivymd.uix.bottomnavigation import MDBottomNavigation, MDBottomNavigationItem
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from ui.screens.dashboard import DashboardScreen
from ui.screens.voting import VotingScreen
from kivy.app import App
from kivy.clock import Clock

from ui.app_theme import (
    ACCENT,
    BG_ROOT,
    NAV_BG,
    NAV_INACTIVE,
    TEXT_PRIMARY,
    style_appbar,
)

class CommunityTabsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_ROOT
        self.build_ui()
    
    def on_enter(self):
        # Update title based on active community
        app = App.get_running_app()
        if hasattr(app, 'active_community') and app.active_community:
            self.toolbar.title = f"Community: {app.active_community['name']}"
            # Force dashboard refresh now that we have a connection
            if hasattr(self, 'dashboard'):
                self.dashboard.on_enter()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        self.toolbar = MDTopAppBar()
        self.toolbar.left_action_items = [
            ["arrow-left", lambda _x: self.go_back()]
        ]
        self.toolbar.right_action_items = [
            ["logout", lambda _x: self.leave_community()]
        ]
        style_appbar(self.toolbar, "Community")
        layout.add_widget(self.toolbar)

        # Only pass props that are safe in __init__. Setting text/panel colors here
        # can fire handlers before KivyMD creates ids['tab_bar'] (crashes on Py 3.12).
        self._nav = MDBottomNavigation(
            selected_color_background=ACCENT,
        )
        if hasattr(self._nav, "elevation"):
            self._nav.elevation = 8

        self.dashboard = DashboardScreen()
        self._nav.add_widget(self.dashboard)

        self.voting = VotingScreen()
        self._nav.add_widget(self.voting)

        def _style_nav(_dt):
            if not self._nav.ids.get("tab_bar"):
                Clock.schedule_once(_style_nav, 0.05)
                return
            self._nav.text_color_active = TEXT_PRIMARY
            self._nav.text_color_normal = NAV_INACTIVE
            self._nav.panel_color = NAV_BG

        Clock.schedule_once(_style_nav, 0)

        layout.add_widget(self._nav)
        self.add_widget(layout)

    def go_back(self):
        App.get_running_app().root.current = 'home'

    def leave_community(self):
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        
        self.logout_dialog = MDDialog(
            title="Logout Confirmation",
            text="Are you sure you want to log out from this community?",
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    on_release=lambda x: self.logout_dialog.dismiss()
                ),
                MDFlatButton(
                    text="LOGOUT",
                    on_release=lambda x: self._do_leave_community()
                ),
            ],
        )
        self.logout_dialog.open()

    def _do_leave_community(self):
        if hasattr(self, 'logout_dialog'):
            self.logout_dialog.dismiss()

        app = App.get_running_app()
        if hasattr(app, 'active_community') and app.active_community:
            name = app.active_community['name']
            print(f"Leaving community: {name}")
            
            from logic.config_manager import ConfigManager
            ConfigManager().remove_community(name)
            
            # Close connection if needed (ConnectionManager is singleton, so maybe just close current?)
            # But we might want to keep it open if we switch, but here we go to home.
            from data.connection_manager import ConnectionManager
            ConnectionManager().close()
            
            app.active_community = None
            self.go_back()
