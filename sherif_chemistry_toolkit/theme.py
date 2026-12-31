"""Shared visual tokens and Tk widgets for Chemistry Toolkit."""
from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk


APP_NAME = "Sherif Chemistry Toolkit Ultimate Plus"
APP_DISPLAY_NAME = "Sherif Chemistry Toolkit Ultimate Plus"
PACKAGE_DIR = Path(__file__).resolve().parent
APP_ICON_PATH = str(PACKAGE_DIR / "assets" / "sherif_chemistry_studio_professional.ico")

# Graphite and deep teal surfaces with mint reserved for active and primary states.
BG = "#181c1d"
PANEL = "#202526"
PANEL2 = "#1d2324"
CARD = "#242b2c"
CARD_ALT = "#2b3334"
TEXT = "#e9eeeb"
SUBTEXT = "#a6b1ac"
TITLE = "#f4f7f5"
ACCENT = "#70e8bb"
ACCENT_HOVER = "#8af3ca"
SUCCESS = "#70e8bb"
WARN = "#d6b778"
DANGER = "#ee8580"
EDGE = "#465251"
SOFT = "#183d37"
CANVAS_BG = "#171c1d"
CANVAS_LINE = "#aab5b0"

BODY_FONT = "Segoe UI"
DISPLAY_FONT = "Segoe UI"
CODE_FONT = "Cascadia Code"

COLORS = {
    "bg": BG,
    "panel": PANEL,
    "panel2": PANEL2,
    "card": CARD,
    "card_alt": CARD_ALT,
    "text": TEXT,
    "muted": SUBTEXT,
    "title": TITLE,
    "accent": ACCENT,
    "accent_hover": ACCENT_HOVER,
    "success": SUCCESS,
    "warning": WARN,
    "danger": DANGER,
    "line": EDGE,
    "canvas_bg": CANVAS_BG,
    "canvas_line": CANVAS_LINE,
    "soft": SOFT,
}


def resource_path(*relative_parts: str) -> Path:
    """Resolve a packaged resource in source and PyInstaller builds."""
    package_root = Path(getattr(sys, "_MEIPASS", PACKAGE_DIR.parent))
    return package_root.joinpath(*relative_parts)


def configure_styles(root: tk.Misc) -> None:
    root.configure(bg=BG)
    root.option_add("*Font", (BODY_FONT, 10))
    root.option_add("*TCombobox*Listbox.background", CARD_ALT)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", SOFT)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=TEXT, font=(BODY_FONT, 10))
    style.configure(
        "TEntry",
        fieldbackground=CARD_ALT,
        foreground=TEXT,
        insertcolor=ACCENT,
        bordercolor=EDGE,
        lightcolor=EDGE,
        darkcolor=EDGE,
        padding=(10, 8),
    )
    style.map(
        "TEntry",
        fieldbackground=[("disabled", PANEL), ("focus", CARD_ALT)],
        bordercolor=[("focus", ACCENT)],
        foreground=[("disabled", SUBTEXT)],
    )
    style.configure(
        "TCombobox",
        fieldbackground=CARD_ALT,
        background=PANEL2,
        foreground=TEXT,
        arrowcolor=ACCENT,
        bordercolor=EDGE,
        lightcolor=EDGE,
        darkcolor=EDGE,
        padding=(9, 7),
    )
    style.configure("Studio.TCombobox", padding=(9, 7))
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", CARD_ALT), ("disabled", PANEL)],
        foreground=[("readonly", TEXT), ("disabled", SUBTEXT)],
        selectbackground=[("readonly", CARD_ALT)],
        selectforeground=[("readonly", TEXT)],
        arrowcolor=[("disabled", SUBTEXT), ("active", ACCENT_HOVER)],
    )
    style.configure(
        "TScrollbar",
        background=PANEL2,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=SUBTEXT,
        lightcolor=PANEL2,
        darkcolor=PANEL2,
    )
    style.map("TScrollbar", background=[("active", CARD_ALT)])
    style.configure("TSeparator", background=EDGE)


def apply_window_icon(window: tk.Misc) -> None:
    try:
        icon = Path(APP_ICON_PATH)
        if icon.exists():
            window.iconbitmap(default=str(icon))
    except tk.TclError:
        return


def safe_zoom(window: tk.Misc) -> None:
    try:
        window.state("zoomed")
    except tk.TclError:
        try:
            width = max(1120, int(window.winfo_screenwidth() * 0.92))
            height = max(760, int(window.winfo_screenheight() * 0.88))
            window.geometry(f"{width}x{height}")
        except tk.TclError:
            return


def make_card(parent: tk.Misc, padx: int = 16, pady: int = 16) -> tk.Frame:
    return tk.Frame(
        parent,
        bg=CARD,
        padx=padx,
        pady=pady,
        bd=0,
        highlightthickness=1,
        highlightbackground=EDGE,
        highlightcolor=EDGE,
    )


def section_header(parent: tk.Misc, title: str, subtitle: str = "") -> tk.Frame:
    header = tk.Frame(parent, bg=CARD)
    tk.Label(
        header,
        text=title,
        bg=CARD,
        fg=TITLE,
        font=(DISPLAY_FONT, 14, "bold"),
        anchor="w",
    ).pack(fill="x")
    if subtitle:
        tk.Label(
            header,
            text=subtitle,
            bg=CARD,
            fg=SUBTEXT,
            font=(BODY_FONT, 9),
            anchor="w",
            justify="left",
            wraplength=940,
        ).pack(fill="x", pady=(4, 0))
    return header


def make_entry(
    parent: tk.Misc,
    textvariable: tk.Variable | None = None,
    default: str = "",
    font: tuple | None = None,
) -> tk.Entry:
    entry = tk.Entry(
        parent,
        textvariable=textvariable,
        bg=CARD_ALT,
        fg=TEXT,
        insertbackground=ACCENT,
        selectbackground=SOFT,
        selectforeground=TEXT,
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=EDGE,
        highlightcolor=ACCENT,
        font=font or (BODY_FONT, 10),
    )
    if default and textvariable is None:
        entry.insert(0, default)
    return entry


def make_spinbox(
    parent: tk.Misc,
    from_: float,
    to: float,
    textvariable: tk.Variable | None = None,
    width: int = 8,
) -> tk.Spinbox:
    return tk.Spinbox(
        parent,
        from_=from_,
        to=to,
        textvariable=textvariable,
        width=width,
        bg=CARD_ALT,
        fg=TEXT,
        insertbackground=ACCENT,
        buttonbackground=PANEL2,
        selectbackground=SOFT,
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=EDGE,
        highlightcolor=ACCENT,
        font=(BODY_FONT, 10),
    )


def make_button(
    parent: tk.Misc,
    text: str,
    command,
    variant: str = "accent",
    width: int = 0,
    compact: bool = False,
) -> tk.Button:
    variants = {
        "accent": (ACCENT, "#10221d", ACCENT_HOVER),
        "success": (SUCCESS, "#10221d", ACCENT_HOVER),
        "warn": (WARN, "#282116", "#e5cb8d"),
        "muted": (CARD_ALT, TEXT, "#374141"),
        "secondary": (CARD_ALT, TEXT, "#374141"),
        "ghost": (CARD, SUBTEXT, CARD_ALT),
    }
    bg, fg, hover_bg = variants.get(variant, variants["accent"])
    button = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=hover_bg,
        activeforeground=fg,
        disabledforeground=SUBTEXT,
        relief="flat",
        bd=0,
        highlightthickness=1 if variant in {"secondary", "ghost", "muted"} else 0,
        highlightbackground=EDGE,
        highlightcolor=ACCENT,
        padx=12 if compact else 17,
        pady=6 if compact else 10,
        width=width,
        cursor="hand2",
        font=(BODY_FONT, 9 if compact else 10, "bold"),
        anchor="center",
    )
    button.bind("<Enter>", lambda _event: button.configure(bg=hover_bg))
    button.bind("<Leave>", lambda _event: button.configure(bg=bg))
    return button


def make_badge(parent: tk.Misc, text: str, color: str | None = None, fg: str | None = None) -> tk.Label:
    background = color or SOFT
    return tk.Label(
        parent,
        text=text,
        bg=background,
        fg=fg or ("#14231f" if background in {ACCENT, SUCCESS, WARN} else TEXT),
        padx=8,
        pady=4,
        font=(BODY_FONT, 8, "bold"),
    )


def style_scrolled_text(widget: tk.Text) -> None:
    widget.configure(
        bg=CARD_ALT,
        fg=TEXT,
        insertbackground=ACCENT,
        selectbackground=SOFT,
        selectforeground=TEXT,
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=EDGE,
        highlightcolor=ACCENT,
        padx=12,
        pady=10,
        font=(CODE_FONT, 10),
    )
