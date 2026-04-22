from kivymd.uix.screen import MDScreen
from kivymd.uix.bottomnavigation import MDBottomNavigation, MDBottomNavigationItem
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from ui.screens.dashboard import DashboardScreen
from ui.screens.voting import VotingScreen

from kivy.app import App

class CommunityTabsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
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
        # Layout
        layout = MDBoxLayout(orientation="vertical")
        
        # Toolbar with Back Action and Leave Option
        self.toolbar = MDTopAppBar(title="Community")
        self.toolbar.left_action_items = [["arrow-left", lambda x: self.go_back()]]
        self.toolbar.right_action_items = [["logout", lambda x: self.leave_community()]]
        layout.add_widget(self.toolbar)
        
        # Navigation
        # Note: Using tuple for color to avoid errors
        nav_layout = MDBottomNavigation(selected_color_background=(1, 0.65, 0, 1))
        
        # Dashboard Tab
        self.dashboard = DashboardScreen()
        nav_layout.add_widget(self.dashboard)

        # Voting Tab
        self.voting = VotingScreen()
        nav_layout.add_widget(self.voting)
        
        # Back Button Logic (Temporary simulation)
        # In a real app we might want a top bar here to "Exit Community"
        
        layout.add_widget(nav_layout)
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
