"""
Shared look & feel: soft dark surfaces, airy spacing, one accent.
Designed to feel modern and breathable (not flat black + heavy chrome).
"""
from kivy.metrics import dp

# Soft darks — slightly blue-tinted, not pure #000
BG_ROOT = (0.07, 0.07, 0.10, 1)
SURFACE = (0.11, 0.11, 0.15, 1)
SURFACE_HIGH = (0.15, 0.15, 0.20, 1)
ACCENT = (0.55, 0.48, 0.95, 1)
ACCENT_DIM = (0.38, 0.32, 0.65, 1)
MUTED = (0.60, 0.62, 0.70, 1)
TEXT_PRIMARY = (0.94, 0.94, 0.97, 1)
SUCCESS_SOFT = (0.35, 0.75, 0.55, 1)
DANGER_SOFT = (0.90, 0.42, 0.45, 1)
WARN_SOFT = (0.95, 0.70, 0.35, 1)

# Layout
PAD_S = dp(12)
PAD_M = dp(20)
PAD_L = dp(28)
RADIUS_CARD = dp(20)
RADIUS_PILL = dp(24)
LIST_SP = dp(12)

# Nav / tabs
NAV_BG = (0.09, 0.09, 0.12, 1)
NAV_INACTIVE = (0.55, 0.56, 0.62, 1)


def style_appbar(bar, title: str) -> None:
    """Lighter app bar: less lift, same readability."""
    bar.title = title
    bar.elevation = 0
    bar.md_bg_color = SURFACE
    if hasattr(bar, "specific_text_color"):
        bar.specific_text_color = TEXT_PRIMARY


def try_material3(theme_cls) -> None:
    if hasattr(theme_cls, "material_style"):
        try:
            theme_cls.material_style = "M3"
        except Exception:
            pass
