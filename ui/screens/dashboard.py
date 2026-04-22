from kivymd.uix.bottomnavigation import MDBottomNavigationItem
from kivymd.uix.list import MDList, ThreeLineAvatarIconListItem, IconLeftWidget, IconRightWidget, ThreeLineListItem
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.floatlayout import FloatLayout
from kivymd.uix.button import MDFloatingActionButton
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.menu import MDDropdownMenu
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp

from ui.app_theme import ACCENT, BG_ROOT, DANGER_SOFT, MUTED, PAD_M, SUCCESS_SOFT

class LongPressMixin:
    def __init__(self, **kwargs):
        self.long_press_callback = kwargs.pop('long_press_callback', None)
        super().__init__(**kwargs)
        self._long_press_event = None
        self._is_long_pressed = False

    def on_touch_down(self, touch):
        # Prevent long press identifying if touching right/left buttons
        # KivyMD ListItems have _right_container and _left_container IDs
        if hasattr(self, 'ids'):
            rc = self.ids.get('_right_container')
            if rc and rc.collide_point(*touch.pos):
                return super().on_touch_down(touch)
            
            lc = self.ids.get('_left_container')
            if lc and lc.collide_point(*touch.pos):
                return super().on_touch_down(touch)

        if self.collide_point(*touch.pos):
            self._long_press_event = Clock.schedule_once(lambda dt: self._dispatch_long_press(touch), 0.6)
            self._is_long_pressed = False
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self._long_press_event:
            self._long_press_event.cancel()
            self._long_press_event = None
        
        if self._is_long_pressed:
            self._is_long_pressed = False
            return True 
        
        return super().on_touch_up(touch)
    
    def _dispatch_long_press(self, touch):
        self._is_long_pressed = True
        if self.long_press_callback:
            self.long_press_callback(self)

class LongPressStandardItem(LongPressMixin, ThreeLineAvatarIconListItem):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._txt_left_pad = dp(16)

class LongPressIncrementItem(LongPressMixin, ThreeLineAvatarIconListItem):
    pass

class DashboardScreen(MDBottomNavigationItem):
    def __init__(self, **kwargs):
        self.current_user_id = None
        # Pass MDBottomNavigationItem properties to super
        kw = kwargs.copy()
        kw.update({'name': 'dashboard', 'text': 'Counters', 'icon': 'view-dashboard'})
        super().__init__(**kw)
        self.build_ui()


    def build_ui(self):
        root = FloatLayout()
        col = MDBoxLayout(
            orientation="vertical",
            md_bg_color=BG_ROOT,
            size_hint=(1, 1),
        )

        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            padding=[PAD_M, dp(8), PAD_M, dp(4)],
        )
        header.add_widget(
            MDLabel(
                text="Counters",
                font_style="H5",
                theme_text_color="Custom",
                text_color=(0.96, 0.96, 0.99, 1),
                valign="center",
            )
        )
        col.add_widget(header)
        col.add_widget(
            MDLabel(
                text="Tap a row for details. Long-press for edit or delete.",
                theme_text_color="Custom",
                text_color=MUTED,
                font_style="Caption",
                size_hint_y=None,
                height=dp(22),
                padding=[PAD_M, 0, PAD_M, dp(4)],
            )
        )

        scroll = MDScrollView(
            bar_width=dp(3),
            bar_color=(*MUTED[:3], 0.28),
            do_scroll_x=False,
        )
        self.list_view = MDList()
        self.list_view.padding = [dp(8), 0, dp(8), dp(12)]
        self.list_view.spacing = dp(4)
        scroll.add_widget(self.list_view)
        col.add_widget(scroll)
        root.add_widget(col)

        self._fab = MDFloatingActionButton(
            icon="plus",
            md_bg_color=ACCENT,
            size_hint=(None, None),
            size=(dp(56), dp(56)),
            pos_hint={"right": 0.97, "y": 0.03},
            elevation=4,
            on_release=lambda _x: self.go_to_create_counter(),
        )
        root.add_widget(self._fab)
        self.add_widget(root)

    def on_enter(self):
        """Called when the tab becomes active."""
        if not self.is_db_connected():
            return
        self.initialize_user()
        self.refresh_counters()
    


    def is_db_connected(self):
        app = App.get_running_app()
        return hasattr(app, 'active_community') and app.active_community is not None

    def initialize_user(self):
        """Ensure we have a valid user ID for logging."""
        if not self.is_db_connected():
            return

        from logic.schema_manager import SchemaManager
        # For now, we assume a default user "Arnau"
        self.current_user_id = SchemaManager().get_or_create_user("Arnau")

    def refresh_counters(self):
        self.list_view.clear_widgets()
        from logic.schema_manager import SchemaManager
        import traceback
        
        try:
            counters = SchemaManager().get_counters_with_totals(self.current_user_id)
            
            if not counters:
                self.list_view.add_widget(ThreeLineListItem(text="No counters yet. Tap + to create one."))
                return

            for c in counters:
                c_id, name, c_type, total, my_count, my_rank, my_pending = c
                
                if c_type == 'increment':
                     self._render_increment_item(c_id, name, total, my_count, my_rank, my_pending)
                else:
                     self._render_standard_item(c_id, name, total, my_count, my_rank, my_pending)

        except Exception as e:
            traceback.print_exc()
            print(f"Error fetching counters: {e}")
            self.list_view.add_widget(ThreeLineListItem(text=f"Error: {e}"))

    def _render_standard_item(self, c_id, name, total, my_count, my_rank, my_pending):
        from kivymd.uix.list import IconRightWidget
        
        pending_str = f" (+{my_pending}?)" if my_pending and my_pending > 0 else ""
        # Standard: Name -> Detail. Right Icon -> Add.
        item = LongPressStandardItem(
            text=f"{name}",
            secondary_text=f"Rank #{my_rank} | My: {my_count}{pending_str} | Total: {total}",
            on_release=lambda x: self.go_to_counter_detail(c_id, name),
            long_press_callback=lambda x, cid=c_id, cname=name: self.show_context_menu(x, cid, cname)
        )
        
        plus_btn = IconRightWidget(
            icon="plus-box",
            theme_text_color="Custom",
            text_color=SUCCESS_SOFT,
            on_release=lambda x: self.open_log_dialog(c_id, name),
        )
        item.add_widget(plus_btn)
        
        self.list_view.add_widget(item)

    def _render_increment_item(self, c_id, name, total, my_count, my_rank, my_pending):
        from kivymd.uix.list import IconLeftWidget, IconRightWidget
        
        pending_str = f" (+{my_pending}?)" if my_pending and my_pending > 0 else ""
        # Increment: Minus -- Text -- Plus. Text -> Detail.
        item = LongPressIncrementItem(
            text=f"{name}",
            secondary_text=f"Rank #{my_rank} | My: {my_count}{pending_str} | Total: {total}",
            on_release=lambda x: self.go_to_counter_detail(c_id, name),
            long_press_callback=lambda x, cid=c_id, cname=name: self.show_context_menu(x, cid, cname)
        )
        
        # Left: Minus
        icon_minus = IconLeftWidget(
            icon="minus-box",
            theme_text_color="Custom",
            text_color=DANGER_SOFT,
            on_release=lambda x: self.submit_increment_log(c_id, -1),
        )
        item.add_widget(icon_minus)
        
        # Right: Plus
        icon_plus = IconRightWidget(
            icon="plus-box",
            theme_text_color="Custom",
            text_color=SUCCESS_SOFT,
            on_release=lambda x: self.submit_increment_log(c_id, 1),
        )
        item.add_widget(icon_plus)

        self.list_view.add_widget(item)

    def go_to_counter_detail(self, counter_id, counter_name):
        from kivy.app import App
        app = App.get_running_app()
        screen = app.root.get_screen('counter_detail')
        screen.setup_details(counter_id, counter_name, self.current_user_id)
        app.root.current = 'counter_detail'

    def show_context_menu(self, item, c_id, name):
        from kivymd.uix.menu import MDDropdownMenu
        menu_items = [
            {
                "text": "Edit Counter",
                "viewclass": "OneLineListItem",
                "on_release": lambda: self.menu_action_edit(c_id, name),
            },
            {
                "text": "Delete Counter",
                "viewclass": "OneLineListItem",
                "on_release": lambda: self.menu_action_delete(c_id, name),
            }
        ]
        self.menu = MDDropdownMenu(
            caller=item,
            items=menu_items,
            width_mult=4,
        )
        self.menu.open()
        
    def menu_action_edit(self, c_id, name):
        self.menu.dismiss()
        self.go_to_edit_counter(c_id, name)

    def menu_action_delete(self, c_id, name):
        self.menu.dismiss()
        self.show_delete_confirmation(c_id, name)

    def show_delete_confirmation(self, c_id, name):
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        
        self.del_dialog = MDDialog(
            title="Delete Counter?",
            text=f"Are you sure you want to delete '{name}'? This cannot be undone.",
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    on_release=lambda x: self.del_dialog.dismiss()
                ),
                MDFlatButton(
                    text="DELETE",
                    theme_text_color="Custom",
                    text_color=(1, 0, 0, 1),
                    on_release=lambda x: self.confirm_delete_counter(c_id)
                ),
            ],
        )
        self.del_dialog.open()

    def confirm_delete_counter(self, c_id):
        from logic.schema_manager import SchemaManager
        from kivymd.toast import toast
        
        if SchemaManager().delete_counter(c_id):
            self.del_dialog.dismiss()
            toast("Counter deleted")
            self.refresh_counters()
        else:
            toast("Error deleting counter")

    def submit_increment_log(self, counter_id, value):
        from logic.schema_manager import SchemaManager
        try:
            SchemaManager().add_log_entry(counter_id, self.current_user_id, float(value))
            self.refresh_counters()
        except ValueError as ve:
            self.show_alert("Rate Limit Hit", str(ve))
        except Exception as e:
            print(f"Log Error: {e}")

    def show_alert(self, title, text):
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        dialog = MDDialog(
            title=title, text=text,
            buttons=[MDFlatButton(text="OK", on_release=lambda x: dialog.dismiss())]
        )
        dialog.open()

    # --- Create Counter (Navigate to Screen) ---
    def go_to_create_counter(self):
        # We assume 'create_counter' screen is registered in ScreenManager
        from kivy.app import App
        App.get_running_app().root.current = 'create_counter'

    # --- Logging Dialog (User Action) ---

    # --- Logging Dialog (User Action) ---
    def open_log_dialog(self, counter_id, counter_name):
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        from kivymd.uix.textfield import MDTextField
        
        self.value_field = MDTextField(hint_text="Value to Add (e.g. 10)", input_type="number", text="1")
        
        self.log_dialog = MDDialog(
            title=f"Add to {counter_name}",
            type="custom",
            content_cls=self.value_field,
            buttons=[
                MDFlatButton(text="CANCEL", on_release=lambda x: self.log_dialog.dismiss()),
                MDFlatButton(text="ADD", on_release=lambda x: self.submit_log(counter_id)),
            ],
        )
        self.log_dialog.open()

    def submit_log(self, counter_id):
        from logic.schema_manager import SchemaManager
        from kivymd.toast import toast
        try:
            value = float(self.value_field.text)
            SchemaManager().add_log_entry(counter_id, self.current_user_id, value)
            self.log_dialog.dismiss()
            self.refresh_counters()
            toast(f"Added {value}")
        except ValueError:
            self.value_field.error = True
        except Exception as e:
            print(f"Log Error: {e}")

    # --- Edit Counter (Navigate to Screen) ---
    def go_to_edit_counter(self, counter_id, counter_name):
        from kivy.app import App
        app = App.get_running_app()
        screen = app.root.get_screen('create_counter')
        screen.setup_edit(counter_id)
        app.root.current = 'create_counter'
