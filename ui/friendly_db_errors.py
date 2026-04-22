"""Map PostgreSQL / driver exceptions to short titles and user hints (language-agnostic heuristics)."""
import re


def explain_db_exception(exc: BaseException) -> tuple[str, str, str]:
    """
    Return (title, short_hint, full_raw_text) for UI.
    `full_raw_text` is the full exception string for a scrollable details area.
    """
    raw = (str(exc) or "").strip()
    if not raw:
        return (
            "Error",
            "An unknown error occurred. See the technical details for more information.",
            raw,
        )

    low = raw.lower()
    # Password / auth (matches EN, ES, and garbled mojibake from mixed encodings)
    if (
        "fatal" in low
        and (
            "password" in low
            or "autentic" in low
            or "authentication" in low
            or "fe_sendauth" in low
            or "denied" in low
            or "usuario" in low
        )
    ) or "password authentication failed" in low:
        return (
            "Database login failed",
            "PostgreSQL rejected the user or password. Verify the user name, password, and database "
            "name; confirm the account exists and is allowed to connect from this computer (see "
            "pg_hba.conf on the server).",
            raw,
        )

    if "connection refused" in low or "could not connect" in low or "econnrefused" in low:
        return (
            "Server not reachable",
            "Nothing is accepting connections on that host and port. Check that PostgreSQL is "
            "running, the port (e.g. 5432 or 5433) is correct, and any firewall allows access.",
            raw,
        )

    if "does not exist" in low and "database" in low:
        return (
            "Database missing",
            "That database name does not exist on the server. Create the database first or use "
            "an existing one.",
            raw,
        )

    if "timeout" in low or "timed out" in low:
        return (
            "Connection timed out",
            "The server did not answer in time. Check host, port, and network.",
            raw,
        )

    return (
        "Database error",
        "See technical details below. If a message is unreadable, set lc_messages to 'C' in "
        "postgresql.conf and restart the server, or use Psycopg 3 (pip install 'psycopg[binary]').",
        raw,
    )


def collapse_whitespace(s: str, max_len: int = 8000) -> str:
    s = re.sub(r"\s+", " ", s)
    if len(s) > max_len:
        s = s[: max_len - 3] + "..."
    return s


def show_db_error_dialog(exc: BaseException, title_override=None):
    """
    Modal dialog: short explanation + scrollable full message (replaces a giant in-form label).
    """
    from kivy.core.window import Window
    from kivy.metrics import dp
    from kivymd.uix.boxlayout import MDBoxLayout
    from kivymd.uix.button import MDFlatButton
    from kivymd.uix.dialog import MDDialog
    from kivymd.uix.label import MDLabel
    from kivymd.uix.scrollview import MDScrollView

    title, hint, full = explain_db_exception(exc)
    if title_override:
        title = title_override
    full = full or str(exc)

    body = MDBoxLayout(
        orientation="vertical", spacing=dp(10), adaptive_height=True, padding=(0, 0, 0, dp(4))
    )
    w = min(Window.width * 0.82, dp(400))
    hint_lbl = MDLabel(
        text=hint,
        size_hint_y=None,
        halign="left",
        text_size=(w - dp(32), None),
    )
    hint_lbl.bind(
        texture_size=lambda *_: hint_lbl.setter("height")(
            hint_lbl, hint_lbl.texture_size[1] + dp(4)
        )
    )
    body.add_widget(hint_lbl)

    scroll = MDScrollView(
        size_hint_y=None, height=dp(180), bar_width=dp(4), do_scroll_x=False
    )
    det = MDLabel(
        text=full,
        halign="left",
        size_hint_y=None,
        text_size=(w - dp(40), None),
        theme_text_color="Secondary",
    )
    det.bind(
        texture_size=lambda *_: det.setter("height")(
            det, max(dp(24), det.texture_size[1] + dp(8))
        )
    )
    scroll.add_widget(det)
    body.add_widget(scroll)

    dialog = MDDialog(
        title=title,
        type="custom",
        content_cls=body,
        size_hint_x=0.9,
        buttons=[
            MDFlatButton(
                text="OK",
                on_release=lambda _x: dialog.dismiss(),
            )
        ],
    )
    dialog.open()
    return dialog
