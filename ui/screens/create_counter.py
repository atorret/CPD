from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDFillRoundFlatButton, MDFlatButton
from kivymd.uix.label import MDLabel
from kivymd.uix.selectioncontrol import MDCheckbox, MDSwitch
from kivymd.uix.scrollview import MDScrollView
from kivy.app import App
from kivy.metrics import dp
import json

from ui.app_theme import BG_ROOT, DANGER_SOFT, MUTED, PAD_M, SURFACE, style_appbar

class CreateCounterScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_ROOT
        self.edit_mode = False
        self.editing_counter_id = None
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        self.toolbar = MDTopAppBar()
        self.toolbar.left_action_items = [["arrow-left", lambda _x: self.go_back()]]
        style_appbar(self.toolbar, "New counter")
        layout.add_widget(self.toolbar)

        scroll = MDScrollView(
            bar_width=dp(3), bar_color=(*MUTED[:3], 0.28), do_scroll_x=False
        )
        content_layout = MDBoxLayout(
            orientation="vertical",
            padding=[PAD_M, dp(12), PAD_M, dp(24)],
            spacing=dp(14),
            adaptive_height=True,
        )
        _line = {
            "mode": "rectangle",
            "line_color_normal": MUTED,
            "fill_color_normal": SURFACE,
        }
        
        # --- Section 1: Basic Info ---
        content_layout.add_widget(MDLabel(text="Basic Information", font_style="H6", theme_text_color="Primary", adaptive_height=True))
        
        self.field_name = MDTextField(hint_text="Counter name (e.g. Km run)", **_line)
        content_layout.add_widget(self.field_name)
        
        # Type Selection (Checkboxes)
        content_layout.add_widget(MDLabel(text="Counter Type:", theme_text_color="Secondary", adaptive_height=True))
        
        # Row 0: Increment (Default)
        row_inc = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        self.chk_inc = MDCheckbox(group="type", active=True, size_hint=(None, None), size=("48dp", "48dp"))
        self.chk_inc.bind(active=self.on_type_checkbox_active)
        row_inc.add_widget(self.chk_inc)
        row_inc.add_widget(MDLabel(text="Step Counter (+/- 1)", valign="center"))
        content_layout.add_widget(row_inc)

        # Row 1: Integer
        row_int = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        self.chk_int = MDCheckbox(group="type", size_hint=(None, None), size=("48dp", "48dp"))
        self.chk_int.bind(active=self.on_type_checkbox_active)
        row_int.add_widget(self.chk_int)
        row_int.add_widget(MDLabel(text="Whole Numbers (e.g. 10, 50)", valign="center"))
        content_layout.add_widget(row_int)
        
        # Row 2: Float
        row_float = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        self.chk_float = MDCheckbox(group="type", size_hint=(None, None), size=("48dp", "48dp"))
        self.chk_float.bind(active=self.on_type_checkbox_active)
        row_float.add_widget(self.chk_float)
        row_float.add_widget(MDLabel(text="Decimal Numbers (e.g. 1.5)", valign="center"))
        content_layout.add_widget(row_float)

        self.selected_type = 'increment'

        self.field_rate_limit = MDTextField(
            hint_text="Min minutes between logs (0 = none)",
            text="0",
            input_type="number",
            **_line,
        )
        content_layout.add_widget(self.field_rate_limit)
        
        # Divider
        content_layout.add_widget(MDBoxLayout(size_hint_y=None, height="20dp"))
        
        # --- Section 2: Validation Rules ---
        content_layout.add_widget(MDLabel(text="Validation Rules", font_style="H6", theme_text_color="Primary", adaptive_height=True))

        # 1. Enable Validation
        row_enable = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        row_enable.add_widget(MDLabel(text="Enable Validation?", size_hint_x=0.7))
        self.switch_validation = MDSwitch()
        row_enable.add_widget(self.switch_validation)
        content_layout.add_widget(row_enable)
        
        # 2. Require Proof
        row_proof = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        row_proof.add_widget(MDLabel(text="Require Photo/Text Proof?", size_hint_x=0.7))
        self.chk_proof = MDCheckbox(size_hint=(None, None), size=("48dp", "48dp"))
        row_proof.add_widget(self.chk_proof)
        content_layout.add_widget(row_proof)

        # 3. Voting Config
        content_layout.add_widget(MDLabel(text="Voting Requirements:", theme_text_color="Primary", adaptive_height=True))
        
        self.field_approval = MDTextField(
            hint_text="Approval threshold (%)", text="51", input_type="number", **_line
        )
        content_layout.add_widget(self.field_approval)

        self.field_timeout = MDTextField(
            hint_text="Timeout (hours)", text="24", input_type="number", **_line
        )
        content_layout.add_widget(self.field_timeout)
        
        # 4. Outcome Logic
        content_layout.add_widget(MDLabel(text="Outcome Strategy:", theme_text_color="Primary", adaptive_height=True))
        
        # Case 1: Multiplier
        self.chk_case1 = MDCheckbox(group="outcome", active=True, size_hint=(None, None), size=("48dp", "48dp"))
        # Defer binding to ensure widgets exist
        
        row_c1 = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        row_c1.add_widget(self.chk_case1)
        row_c1.add_widget(MDLabel(text="Bonus: Unverified = 1x, Verified = X * Value", valign="center"))
        content_layout.add_widget(row_c1)
        
        self.field_multiplier = MDTextField(
            hint_text="Multiplier X (e.g. 2.0)",
            text="2.0",
            input_type="number",
            opacity=1,
            disabled=False,
            **_line,
        )
        content_layout.add_widget(self.field_multiplier)
        
        # Case 2: Strict
        self.chk_case2 = MDCheckbox(group="outcome", size_hint=(None, None), size=("48dp", "48dp"))
        row_c2 = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        row_c2.add_widget(self.chk_case2)
        row_c2.add_widget(MDLabel(text="Strict: Only Verified counts are added", valign="center"))
        content_layout.add_widget(row_c2)

        # Case 3: Dual Ledger
        self.chk_case3 = MDCheckbox(group="outcome", size_hint=(None, None), size=("48dp", "48dp"))
        row_c3 = MDBoxLayout(orientation="horizontal", spacing="10dp", adaptive_height=True)
        row_c3.add_widget(self.chk_case3)
        row_c3.add_widget(MDLabel(text="Dual: Track Verified vs Raw separately", valign="center"))
        content_layout.add_widget(row_c3)

        self.selected_outcome = "multiplier" # Default
        
        # Bind checkboxes NOW that field_multiplier exists
        self.chk_case1.bind(active=self.on_outcome_checkbox_active)
        self.chk_case2.bind(active=self.on_outcome_checkbox_active)
        self.chk_case3.bind(active=self.on_outcome_checkbox_active)

        # Footer with Buttons
        self.footer = MDBoxLayout(padding="20dp", spacing="10dp", adaptive_height=True)
        
        self.btn_delete = MDFillRoundFlatButton(
            text="Delete",
            font_size="16sp",
            md_bg_color=(*DANGER_SOFT[:3], 0.25),
            theme_text_color="Custom",
            text_color=DANGER_SOFT,
            size_hint=(0.5, None),
            height=dp(48),
            on_release=self.delete_current_counter,
        )
        self.btn_delete.opacity = 0
        self.btn_delete.disabled = True
        
        self.btn_create = MDFillRoundFlatButton(
            text="Create counter",
            font_size="16sp",
            size_hint=(1, None),
            height=dp(48),
            on_release=self.submit_create,
        )
        
        self.footer.add_widget(self.btn_delete)
        self.footer.add_widget(self.btn_create)
        content_layout.add_widget(self.footer)
        
        # Add content to scroll
        scroll.add_widget(content_layout)
        layout.add_widget(scroll)

        self.add_widget(layout)

    def on_enter(self):
        # Reset if not in edit mode (optional, but good for clean state)
        # But we need a way to trigger 'Edit Mode' externally.
        # We will use a separate method 'setup_edit' called before switching.
        pass

    def setup_edit(self, counter_id):
        from logic.schema_manager import SchemaManager
        sm = SchemaManager()
        data = sm.get_counter_by_id(counter_id)
        if not data:
            print("Error loading counter")
            return

        self.edit_mode = True
        self.editing_counter_id = counter_id
        
        # Populate Fields
        c_id, name, c_type, config_json = data
        self.field_name.text = name
        
        # Type
        if c_type == 'increment':
            self.chk_inc.active = True
        elif c_type == 'int':
            self.chk_int.active = True
        else:
            self.chk_float.active = True
            
        # Parse Config
        config = json.loads(config_json if isinstance(config_json, str) else json.dumps(config_json))
        
        self.field_rate_limit.text = str(config.get("rate_limit_minutes", 0))
        
        val = config.get("validation", {})
        self.switch_validation.active = val.get("active", False)
        self.chk_proof.active = val.get("require_proof", False)
        
        voting = val.get("voting", {})
        self.field_approval.text = str(voting.get("min_approval_percent", 51))
        self.field_timeout.text = str(voting.get("timeout_hours", 24))
        
        outcome = val.get("outcome", {})
        o_type = outcome.get("type", "multiplier")
        
        if o_type == "multiplier":
            self.chk_case1.active = True
            self.field_multiplier.text = str(outcome.get("multiplier", 1.0))
        elif o_type == "strict":
            self.chk_case2.active = True
        elif o_type == "dual_ledger":
            self.chk_case3.active = True

        # Update UI text
        self.toolbar.title = "Edit counter"
        self.btn_create.text = "Save changes"
        self.btn_create.size_hint_x = 0.5
        
        # Show Delete
        self.btn_delete.opacity = 1
        self.btn_delete.disabled = False
        self.btn_delete.size_hint_x = 0.5

    def reset_form(self):
        self.edit_mode = False
        self.editing_counter_id = None
        self.toolbar.title = "New counter"

        self.btn_create.text = "Create counter"
        self.btn_create.size_hint_x = 1
        
        self.btn_delete.opacity = 0
        self.btn_delete.disabled = True
        self.btn_delete.size_hint_x = None
        self.btn_delete.width = 0
        
        self.field_name.text = ""
        self.chk_inc.active = True
        self.field_rate_limit.text = "0"
        self.switch_validation.active = False
        self.chk_proof.active = False
        self.field_approval.text = "51"
        self.field_timeout.text = "24"
        self.chk_case1.active = True
        self.field_multiplier.text = "2.0"

    def delete_current_counter(self, instance):
        if not self.editing_counter_id: 
            return
            
        from logic.schema_manager import SchemaManager
        try:
            SchemaManager().delete_counter(self.editing_counter_id)
            self.go_back()
        except Exception as e:
            print(f"Error deleting counter: {e}")

    def on_type_checkbox_active(self, checkbox, value):
        if value:
            if checkbox == self.chk_inc:
                self.selected_type = 'increment'
            elif checkbox == self.chk_int:
                self.selected_type = 'int'
            else:
                self.selected_type = 'float'

    def go_back(self):
        self.reset_form() # Clean up when leaving
        App.get_running_app().root.current = 'community_tabs'

    def on_outcome_checkbox_active(self, checkbox, value):
        if not value: return
        
        if checkbox == self.chk_case1:
            self.selected_outcome = "multiplier"
            self.field_multiplier.disabled = False
            self.field_multiplier.opacity = 1
        elif checkbox == self.chk_case2:
            self.selected_outcome = "strict"
            self.field_multiplier.disabled = True
            self.field_multiplier.opacity = 0.5
        elif checkbox == self.chk_case3:
            self.selected_outcome = "dual_ledger"
            self.field_multiplier.disabled = True
            self.field_multiplier.opacity = 0.5

    def submit_create(self, instance):
        name = self.field_name.text
        if not name:
            self.field_name.error = True
            return

        # Outcome Config Construction
        outcome_config = {}
        if self.selected_outcome == "multiplier":
            outcome_config = {
                "type": "multiplier",
                "multiplier": float(self.field_multiplier.text or 1.0),
                "on_reject": "standard" # Fallback to 1x
            }
        elif self.selected_outcome == "strict":
            outcome_config = {
                "type": "strict",
                "on_reject": "ignore"
            }
        elif self.selected_outcome == "dual_ledger":
            outcome_config = {
                "type": "dual_ledger"
            }

        # Construct Config JSON
        config = {
            "rate_limit_minutes": int(self.field_rate_limit.text or 0),
            "validation": {
                "active": self.switch_validation.active,
                "require_proof": self.chk_proof.active,
                "voting": {
                    "min_votes": 1, 
                    "timeout_hours": int(self.field_timeout.text or 24),
                    "min_approval_percent": int(self.field_approval.text or 51)
                },
                "outcome": outcome_config
            }
        }

        # Save to DB
        from logic.schema_manager import SchemaManager
        sm = SchemaManager()
        try:
             if self.edit_mode and self.editing_counter_id:
                 sm.update_counter(self.editing_counter_id, name, self.selected_type, config)
             else:
                 sm.add_counter(name, c_type=self.selected_type, config=config)
             self.go_back()
        except Exception as e:
             print(f"Error saving counter: {e}")
