from kivymd.uix.bottomnavigation import MDBottomNavigationItem
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDIconButton
from kivymd.uix.scrollview import MDScrollView
from kivy.metrics import dp

from ui.app_theme import (
    ACCENT,
    BG_ROOT,
    MUTED,
    PAD_M,
    RADIUS_CARD,
    SUCCESS_SOFT,
    SURFACE,
    DANGER_SOFT,
)


class VotingScreen(MDBottomNavigationItem):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "voting"
        self.text = "Voting"
        self.icon = "poll"
        self.current_user_id = None
        self.build_ui()

    def build_ui(self):
        layout = MDBoxLayout(orientation="vertical", md_bg_color=BG_ROOT)

        title_box = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            padding=[PAD_M, dp(20), PAD_M, dp(8)],
        )
        title_box.add_widget(
            MDLabel(
                text="Voting",
                font_style="H5",
                theme_text_color="Custom",
                text_color=(0.96, 0.96, 0.99, 1),
            )
        )
        title_box.add_widget(
            MDLabel(
                text="Swipe cards and tap thumbs to resolve pending proofs.",
                theme_text_color="Custom",
                text_color=MUTED,
                font_style="Body2",
            )
        )
        layout.add_widget(title_box)

        self.scroll = MDScrollView(
            bar_width=dp(3), bar_color=(*MUTED[:3], 0.28), do_scroll_x=False
        )
        self.val_list = MDBoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=[PAD_M, 0, PAD_M, dp(24)],
            adaptive_height=True,
        )
        self.scroll.add_widget(self.val_list)
        layout.add_widget(self.scroll)
        self.add_widget(layout)

    def on_enter(self):
        self.load_validations()

    def load_validations(self):
        try:
            self.val_list.clear_widgets()
            self.val_list.add_widget(
                MDLabel(
                    text="Pending",
                    font_style="Subtitle1",
                    size_hint_y=None,
                    height=dp(32),
                    theme_text_color="Custom",
                    text_color=MUTED,
                )
            )
            from logic.schema_manager import SchemaManager

            sm = SchemaManager()
            self.current_user_id = sm.get_or_create_user("Arnau")
            validations = sm.get_pending_validations(self.current_user_id)

            if not validations:
                self.val_list.add_widget(
                    MDLabel(
                        text="You're all caught up. Nothing to vote on right now.",
                        halign="left",
                        theme_text_color="Custom",
                        text_color=MUTED,
                    )
                )
                return

            for v in validations:
                log_id, c_name, u_name, value, proof = v
                self.val_list.add_widget(
                    self.create_card(log_id, c_name, u_name, value, proof)
                )
        except Exception as e:
            import traceback

            traceback.print_exc()
            self.val_list.add_widget(
                MDLabel(
                    text=f"Couldn't load items: {e}",
                    halign="center",
                    theme_text_color="Error",
                )
            )

    def create_card(self, log_id, c_name, u_name, value, proof):
        card = MDCard(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(200),
            padding=dp(18),
            spacing=dp(6),
            radius=[RADIUS_CARD, RADIUS_CARD, RADIUS_CARD, RADIUS_CARD],
            elevation=0,
            md_bg_color=SURFACE,
        )
        card.add_widget(
            MDLabel(
                text=f"{c_name} · {value}",
                font_style="H6",
                halign="center",
            )
        )
        card.add_widget(
            MDLabel(
                text=f"By {u_name}",
                font_style="Body1",
                halign="center",
                theme_text_color="Custom",
                text_color=MUTED,
            )
        )
        proof_text = proof if proof else "No proof attached"
        card.add_widget(
            MDLabel(
                text=proof_text,
                theme_text_color="Custom",
                text_color=(0.75, 0.76, 0.8, 1),
                halign="center",
            )
        )
        actions = MDBoxLayout(
            adaptive_height=True, spacing=dp(56), pos_hint={"center_x": 0.5}
        )
        actions.add_widget(
            MDIconButton(
                icon="thumb-down-outline",
                theme_text_color="Custom",
                text_color=DANGER_SOFT,
                icon_size=dp(36),
                on_release=lambda _x, lid=log_id: self.vote(card, lid, False),
            )
        )
        actions.add_widget(
            MDIconButton(
                icon="thumb-up-outline",
                theme_text_color="Custom",
                text_color=SUCCESS_SOFT,
                icon_size=dp(36),
                on_release=lambda _x, lid=log_id: self.vote(card, lid, True),
            )
        )
        card.add_widget(actions)
        return card

    def vote(self, card_widget, log_id, vote_val):
        from logic.schema_manager import SchemaManager

        if SchemaManager().cast_vote(log_id, self.current_user_id, vote_val):
            self.val_list.remove_widget(card_widget)
            if len(self.val_list.children) <= 1:
                self.val_list.add_widget(
                    MDLabel(
                        text="All done for now.",
                        halign="left",
                        theme_text_color="Custom",
                        text_color=ACCENT,
                    )
                )
