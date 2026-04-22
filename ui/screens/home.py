from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.list import MDList, TwoLineAvatarIconListItem, IconLeftWidget, IconRightWidget
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.button import MDFillRoundFlatIconButton
from kivymd.uix.label import MDLabel
from kivy.metrics import dp
from kivy.app import App

class HomeScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical")
        
        # App Bar
        toolbar = MDTopAppBar(title="Social Multi-Counter")
        toolbar.elevation = 4
        layout.add_widget(toolbar)

        # Content
        content = MDBoxLayout(orientation="vertical", padding="20dp", spacing="10dp")
        
        # Actions Area
        actions = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True, pos_hint={"center_x": .5})
        
        btn_join = MDFillRoundFlatIconButton(
            text="Join Community",
            icon="account-plus",
            on_release=self.go_to_join
        )
        btn_create = MDFillRoundFlatIconButton(
            text="Create New",
            icon="plus-box",
            md_bg_color=(0, 0.5, 0.5, 1), # Teal-ish
            on_release=self.go_to_create
        )
        
        actions.add_widget(btn_join)
        actions.add_widget(btn_create)
        content.add_widget(actions)

        # List Title
        content.add_widget(MDLabel(
            text="My Communities", 
            font_style="H6", 
            size_hint_y=None, 
            height=dp(40)
        ))

        # Communities List
        scroll = MDScrollView()
        self.list_view = MDList()
        
        scroll.add_widget(self.list_view)
        content.add_widget(scroll)
        
        layout.add_widget(content)
        self.add_widget(layout)

    def on_enter(self):
        """Refresh the list of communities when entering the screen."""
        self.refresh_communities()

    def refresh_communities(self):
        self.list_view.clear_widgets()
        
        from logic.config_manager import ConfigManager
        communities = ConfigManager().get_communities()
        
        if not communities:
             pass

        for comm in communities:
            item = TwoLineAvatarIconListItem(
                text=comm["name"],
                secondary_text=f"Schema: {comm['schema']}",
                on_release=lambda x, c=comm: self.open_community(c)
            )
            icon = IconLeftWidget(icon="account-group")
            arrow = IconRightWidget(icon="chevron-right")
            item.add_widget(icon)
            item.add_widget(arrow)
            self.list_view.add_widget(item)

    def go_to_join(self, instance):
        App.get_running_app().root.current = 'join'

    def go_to_create(self, instance):
        App.get_running_app().root.current = 'create'

    def open_community(self, community_data):
        print(f"Opening {community_data['name']}")
        
        # Set Active Context
        app = App.get_running_app()
        app.active_community = community_data
        
        # Initialize DB Connection for this community
        from data.connection_manager import ConnectionManager
        conn = community_data['connection']
        
        # Standard PostgreSQL URI: postgresql://user:pass@host:port/dbname
        conn_string = f"postgresql://{conn['user']}:{conn['password']}@{conn['host']}:{conn['port']}/{conn['dbname']}"
        
        if "sqlite" in conn['host']:
             raise Exception("SQLite not supported in Psycopg2 mode")

        try:
             cm = ConnectionManager()
             # Pass schema to ensure search_path is set
             cm.initialize_db(conn_string, schema=community_data.get('schema'))
             
        except Exception as e:
             print(f"Error connecting: {e}")
             from kivymd.uix.dialog import MDDialog
             from kivymd.uix.button import MDFlatButton
             dialog = MDDialog(
                 title="Connection Failed",
                 text=str(e),
                 buttons=[MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())]
             )
             dialog.open()
             # CRITICAL: Do not proceed if connection failed
             return

        # Transition to the Tabs Screen
        app.root.current = 'community_tabs'
