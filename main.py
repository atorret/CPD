from kivymd.app import MDApp
from kivymd.uix.screenmanager import MDScreenManager
from kivy.core.window import Window

from ui.app_theme import BG_ROOT, try_material3

# Import Screens
from ui.screens.home import HomeScreen
from ui.screens.join_community import JoinCommunityScreen
from ui.screens.create_community import CreateCommunityScreen
from ui.screens.community_tabs import CommunityTabsScreen

# Set window size for testing
Window.size = (360, 640)
Window.clearcolor = BG_ROOT

class SocialMultiCounterApp(MDApp):
    def build(self):
        self.theme_cls.theme_style = "Dark"
        # Deep blue-violet primary reads "modern app" and pairs with soft surfaces
        self.theme_cls.primary_palette = "Indigo"
        try_material3(self.theme_cls)
        if hasattr(self.theme_cls, "primary_light_hue"):
            self.theme_cls.primary_hue = "500"
        self.theme_cls.accent_palette = "Blue"
        
        # Root Screen Manager
        sm = MDScreenManager()
        
        # Add Screens
        sm.add_widget(HomeScreen(name='home'))
        sm.add_widget(JoinCommunityScreen(name='join'))
        sm.add_widget(CreateCommunityScreen(name='create'))
        sm.add_widget(CommunityTabsScreen(name='community_tabs'))
        
        sm.current = 'home'
        from ui.screens.create_counter import CreateCounterScreen
        sm.add_widget(CreateCounterScreen(name='create_counter'))
        
        from ui.screens.counter_detail import CounterDetailScreen
        sm.add_widget(CounterDetailScreen(name='counter_detail'))
        
        return sm

    def on_start(self):
        print("App Started - Managers Ready")

if __name__ == '__main__':
    SocialMultiCounterApp().run()
