from kivymd.uix.screen import MDScreen
from kivymd.uix.list import MDList, OneLineListItem, TwoLineAvatarIconListItem, IconLeftWidget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.tab import MDTabsBase, MDTabs
from kivymd.uix.floatlayout import MDFloatLayout
from kivymd.uix.scrollview import MDScrollView
from kivy.uix.image import Image
import matplotlib.pyplot as plt
import tempfile
import pandas as pd

from ui.app_theme import ACCENT, BG_ROOT, MUTED, style_appbar

# Define Tabs
class RankingTab(MDFloatLayout, MDTabsBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.list_view = MDList()
        scroll = MDScrollView()
        scroll.add_widget(self.list_view)
        self.add_widget(scroll)

    def update_ranking(self, counter_id, current_user_id=None):
        self.list_view.clear_widgets()
        from logic.schema_manager import SchemaManager
        leaderboard = SchemaManager().get_counter_leaderboard(counter_id)
        
        if not leaderboard:
            self.list_view.add_widget(OneLineListItem(text="No data yet."))
            return

        for rank, (uid, user, total) in enumerate(leaderboard, 1):
             # 0 value users are included now
             icon = "numeric-1-circle" if rank == 1 else \
                   "numeric-2-circle" if rank == 2 else \
                   "numeric-3-circle" if rank == 3 else "account"
             
             is_me = (uid == current_user_id)
             text_str = f"#{rank} {user} (You)" if is_me else f"#{rank} {user}"
             
             item = TwoLineAvatarIconListItem(
                text=text_str,
                secondary_text=f"Score: {total}"
             )
             
             if is_me:
                 item.theme_text_color = "Custom"
                 item.text_color = ACCENT
                 item.secondary_theme_text_color = "Custom"
                 item.secondary_text_color = (*ACCENT[:3], 0.85)
                 
             item.add_widget(IconLeftWidget(icon=icon))
             self.list_view.add_widget(item)

class AnalyticsTab(MDFloatLayout, MDTabsBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Image widget for matplotlib output
        self.image = Image(allow_stretch=True, keep_ratio=True, size_hint=(1, 1))
        self.add_widget(self.image)
        self.counter_id = None

    def update_stats(self, counter_id):
        self.counter_id = counter_id
        # We can run this slightly delayed to avoid UI freeze if heavy
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: self.generate_plot(), 0.1)

    def generate_plot(self):
        from logic.schema_manager import SchemaManager
        
        history = SchemaManager().get_counter_history(self.counter_id)
        
        # Create a fresh figure
        plt.clf()
        plt.close('all')
        
        if not history:
            # Maybe show placeholder or text
             fig, ax = plt.subplots()
             ax.text(0.5, 0.5, 'No data available', ha='center', va='center')
             ax.axis('off')
        else:
            try:
                # (user, value, timestamp)
                df = pd.DataFrame(history, columns=['user', 'value', 'timestamp'])
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                
                # Setup specific styling
                plt.style.use('dark_background')
                fig = plt.figure(figsize=(6, 8))
                
                # Subplot 1: Daily Activity (Global)
                ax1 = plt.subplot(2, 1, 1)
                
                # Check dtypes
                if not df.empty:
                    df_daily = df.set_index('timestamp').resample('D')['value'].sum()
                    df_daily.plot(kind='bar', color='#7C6CF5', ax=ax1)
                    
                    # Format ticks dates
                    ticks = ax1.get_xticks()
                    if len(ticks) > 5:
                        # Reduce ticks
                        n_ticks = 5
                        step = max(1, len(ticks)//n_ticks)
                        ax1.set_xticks(ticks[::step])
                
                ax1.set_title('Daily Activity (Global)')
                ax1.set_xlabel('')
                plt.xticks(rotation=45)
                
                # Subplot 2: Hourly Activity
                ax2 = plt.subplot(2, 1, 2)
                if not df.empty:
                    df['hour'] = df['timestamp'].dt.hour
                    df.groupby('hour')['value'].sum().plot(kind='bar', color='#5BC0BE', ax=ax2)
                ax2.set_title('Hourly Activity (Global)')
                
                plt.tight_layout()
            except Exception as e:
                print(f"Plotting error: {e}")
                fig, ax = plt.subplots()
                ax.text(0.5, 0.5, f'Error: {e}', ha='center')
        
        # Save to temp
        try:
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            plt.savefig(tmp.name, facecolor=fig.get_facecolor(), edgecolor='none')
            tmp.close()
            
            self.image.source = tmp.name
            self.image.reload()
        except Exception as e:
             print(f"Save plot error: {e}")

class CounterDetailScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_ROOT
        self.counter_id = None
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        self.toolbar = MDTopAppBar()
        self.toolbar.left_action_items = [["arrow-left", lambda _x: self.go_back()]]
        style_appbar(self.toolbar, "Details")
        layout.add_widget(self.toolbar)

        self.tabs = MDTabs(
            tab_hint_x=True,
            text_color_active=ACCENT,
            text_color_normal=MUTED,
            background_color=BG_ROOT,
        )
        if hasattr(self.tabs, "indicator_color"):
            self.tabs.indicator_color = (*ACCENT[:3], 0.55)
        
        self.ranking_tab = RankingTab(title="Ranking")
        self.stats_tab = AnalyticsTab(title="Stats")
        
        self.tabs.add_widget(self.ranking_tab)
        self.tabs.add_widget(self.stats_tab)
        
        layout.add_widget(self.tabs)
        self.add_widget(layout)
        
    def setup_details(self, counter_id, counter_name, current_user_id=None):
        self.counter_id = counter_id
        self.toolbar.title = f"{counter_name}"
        
        self.ranking_tab.update_ranking(counter_id, current_user_id)
        self.stats_tab.update_stats(counter_id)

    def go_back(self):
        from kivy.app import App
        app = App.get_running_app()
        # Return to the Community Tabs (Dashboard/Voting) instead of Home
        app.root.current = 'community_tabs'

