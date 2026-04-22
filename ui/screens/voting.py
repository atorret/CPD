from kivymd.uix.bottomnavigation import MDBottomNavigationItem
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDIconButton
from kivymd.uix.scrollview import MDScrollView
from kivy.metrics import dp

class VotingScreen(MDBottomNavigationItem):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'voting'
        self.text = 'Voting'
        # 'vote' might be invalid MDIcon, using 'vote-outline' or 'poll'
        self.icon = 'poll' 
        self.current_user_id = None
        self.build_ui()

    def build_ui(self):
        print("VotingScreen: Building UI")
        layout = MDBoxLayout(orientation="vertical")
        
        # Section Title Container (replacing Toolbar)
        title_box = MDBoxLayout(adaptive_height=True, padding="15dp")
        title_box.add_widget(MDLabel(
            text="Governance & Voting", 
            font_style="H6", 
            halign="center"
        ))
        layout.add_widget(title_box)

        # Content Area - Scrollable List
        self.scroll = MDScrollView()
        self.val_list = MDBoxLayout(orientation="vertical", spacing="20dp", padding="20dp", adaptive_height=True)
        
        self.scroll.add_widget(self.val_list)
        layout.add_widget(self.scroll)
        
        self.add_widget(layout)



    def on_enter(self):
        print("VotingScreen: on_enter")
        self.load_validations()

    def load_validations(self):
        try:
            print("VotingScreen: Loading validations...")
            self.val_list.clear_widgets()
            
            # Sub-header
            self.val_list.add_widget(MDLabel(
                text="Pending Validations", 
                font_style="Subtitle1", 
                size_hint_y=None, 
                height=dp(30),
                halign="center",
                theme_text_color="Secondary"
            ))

            from logic.schema_manager import SchemaManager
            sm = SchemaManager()
            # Ideally this user_id should come from the App context
            # For consistency, we use the same user as dashboard
            self.current_user_id = sm.get_or_create_user("Arnau") 
            print(f"Current User: {self.current_user_id}")
            
            validations = sm.get_pending_validations(self.current_user_id)
            print(f"Validations found: {len(validations) if validations else 0}")
            
            if not validations:
                self.val_list.add_widget(MDLabel(text="No pending validations to vote on.", halign="center"))
                return

            for v in validations:
                log_id, c_name, u_name, value, proof = v
                self.val_list.add_widget(self.create_card(log_id, c_name, u_name, value, proof))

        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Error loading validations: {e}")
            self.val_list.add_widget(MDLabel(text=f"Error: {e}", halign="center"))

    def create_card(self, log_id, c_name, u_name, value, proof):
        card = MDCard(
            orientation="vertical",
            size_hint=(None, None),
            size=("320dp", "220dp"),
            pos_hint={"center_x": .5},
            padding="15dp",
            radius=[15],
            elevation=3
        )
        
        card.add_widget(MDLabel(text=f"{c_name}: {value}", font_style="H6", halign="center"))
        card.add_widget(MDLabel(text=f"User: {u_name}", font_style="Subtitle1", halign="center"))
        
        proof_text = proof if proof else "No Proof"
        card.add_widget(MDLabel(text=f"Proof: {proof_text}", theme_text_color="Hint", halign="center"))
        
        actions = MDBoxLayout(adaptive_height=True, spacing="40dp", pos_hint={"center_x": .5})
        
        # YES = True, NO = False
        btn_no = MDIconButton(
            icon="thumb-down", 
            theme_text_color="Custom", 
            text_color=(1, 0, 0, 1),
            icon_size="32dp",
            on_release=lambda x: self.vote(card, log_id, False)
        )
        btn_yes = MDIconButton(
            icon="thumb-up", 
            theme_text_color="Custom", 
            text_color=(0, 1, 0, 1),
            icon_size="32dp",
            on_release=lambda x: self.vote(card, log_id, True)
        )
        
        actions.add_widget(btn_no)
        actions.add_widget(btn_yes)
        card.add_widget(actions)
        return card

    def vote(self, card_widget, log_id, vote_val):
        from logic.schema_manager import SchemaManager
        if SchemaManager().cast_vote(log_id, self.current_user_id, vote_val):
            # Remove card immediately
            self.val_list.remove_widget(card_widget)
            
            # Check if empty (only title remains?)
            if len(self.val_list.children) <= 1: 
                self.val_list.add_widget(MDLabel(text="All caught up!", halign="center"))


