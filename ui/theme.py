"""The dark colour scheme and ttk style sheet for the GUI.

Everything visual lives here, so the tabs only ever name a *role*
(``"Accent.TButton"``, ``theme.OK``) rather than a hard-coded colour.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

BG = "#0d1117"          # window background
BG_PANEL = "#161b22"    # slightly raised panels
BG_INPUT = "#010409"    # text areas and entry fields
BG_HOVER = "#21262d"    # button rest state

FG = "#e6edf3"          # primary text
FG_DIM = "#8b949e"      # secondary text and hints
FG_FAINT = "#6e7681"    # least important text

BORDER = "#30363d"
ACCENT = "#2f81f7"
ACCENT_HOVER = "#388bfd"
ACCENT_PRESS = "#1f6feb"
ON_ACCENT = "#ffffff"

OK = "#3fb950"
WARN = "#d29922"
ERROR = "#f85149"

# --------------------------------------------------------------------------
# Fonts
# --------------------------------------------------------------------------

# Sizes are deliberately modest: the target machine runs a 1280x720 display at
# 150% scaling, which leaves roughly 1280x672 of usable space.  Every pixel of
# chrome here is a pixel the text areas do not get.
UI_FONT = ("Segoe UI", 9)
UI_FONT_SMALL = ("Segoe UI", 8)
UI_FONT_BOLD = ("Segoe UI", 9, "bold")
UI_FONT_TITLE = ("Segoe UI", 13, "bold")
UI_FONT_SUB = ("Segoe UI", 8)
MONO_FONT = ("Consolas", 9)
MONO_FONT_SMALL = ("Consolas", 8)


# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------

def apply_theme(root: tk.Misc) -> ttk.Style:
    """Configure every ttk widget style used by the application."""

    style = ttk.Style(root)
    # 'clam' is the most configurable built-in theme -- the default Windows
    # theme ignores most of the colour options below.
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(background=BG)

    # -- containers ---------------------------------------------------------
    style.configure(".", background=BG, foreground=FG, font=UI_FONT)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=BG_PANEL)
    style.configure("Card.TFrame", background=BG_PANEL,
                    relief="flat", borderwidth=0)

    # -- labels -------------------------------------------------------------
    style.configure("TLabel", background=BG, foreground=FG, font=UI_FONT)
    style.configure("Dim.TLabel", background=BG, foreground=FG_DIM, font=UI_FONT_SMALL)
    style.configure("Faint.TLabel", background=BG, foreground=FG_FAINT, font=UI_FONT_SMALL)
    style.configure("Bold.TLabel", background=BG, foreground=FG, font=UI_FONT_BOLD)
    style.configure("Title.TLabel", background=BG, foreground=FG, font=UI_FONT_TITLE)
    style.configure("Sub.TLabel", background=BG, foreground=FG_DIM, font=UI_FONT_SUB)
    style.configure("OK.TLabel", background=BG, foreground=OK, font=UI_FONT_BOLD)
    style.configure("Warn.TLabel", background=BG, foreground=WARN, font=UI_FONT_BOLD)
    style.configure("Error.TLabel", background=BG, foreground=ERROR, font=UI_FONT_BOLD)
    style.configure("Panel.TLabel", background=BG_PANEL, foreground=FG, font=UI_FONT)

    # -- label frames -------------------------------------------------------
    style.configure("Card.TLabelframe", background=BG, bordercolor=BORDER,
                    relief="solid", borderwidth=1)
    style.configure("Card.TLabelframe.Label", background=BG, foreground=FG_DIM,
                    font=UI_FONT_SMALL)

    # -- buttons ------------------------------------------------------------
    style.configure(
        "TButton",
        background=BG_HOVER, foreground=FG, bordercolor=BORDER,
        focuscolor=BG_HOVER, relief="flat", borderwidth=1,
        padding=(11, 5), font=UI_FONT,
    )
    style.map(
        "TButton",
        background=[("pressed", "#30363d"), ("active", "#2d333b"),
                    ("disabled", "#161b22")],
        foreground=[("disabled", FG_FAINT)],
    )

    style.configure(
        "Accent.TButton",
        background=ACCENT, foreground=ON_ACCENT, bordercolor=ACCENT,
        focuscolor=ACCENT, relief="flat", borderwidth=1,
        padding=(13, 6), font=UI_FONT_BOLD,
    )
    style.map(
        "Accent.TButton",
        background=[("pressed", ACCENT_PRESS), ("active", ACCENT_HOVER),
                    ("disabled", "#21262d")],
        foreground=[("disabled", FG_FAINT)],
    )

    style.configure(
        "OK.TButton",
        background="#238636", foreground="#ffffff", bordercolor="#238636",
        focuscolor="#238636", relief="flat", borderwidth=1,
        padding=(13, 6), font=UI_FONT_BOLD,
    )
    style.map(
        "OK.TButton",
        background=[("pressed", "#1a6f2c"), ("active", "#2ea043"),
                    ("disabled", "#21262d")],
        foreground=[("disabled", FG_FAINT)],
    )

    style.configure(
        "Ghost.TButton",
        background=BG, foreground=FG_DIM, bordercolor=BORDER,
        focuscolor=BG, relief="flat", borderwidth=1, padding=(8, 3),
        font=UI_FONT_SMALL,
    )
    style.map(
        "Ghost.TButton",
        background=[("pressed", BG_HOVER), ("active", BG_HOVER)],
        foreground=[("active", FG)],
    )

    # -- entries ------------------------------------------------------------
    style.configure(
        "TEntry",
        fieldbackground=BG_INPUT, foreground=FG, bordercolor=BORDER,
        lightcolor=BORDER, darkcolor=BORDER, insertcolor=ACCENT,
        selectbackground=ACCENT, selectforeground=ON_ACCENT,
        padding=(6, 4), relief="flat", borderwidth=1,
    )
    style.map(
        "TEntry",
        bordercolor=[("focus", ACCENT)],
        lightcolor=[("focus", ACCENT)],
        darkcolor=[("focus", ACCENT)],
        foreground=[("disabled", FG_FAINT)],
    )

    # -- combo boxes --------------------------------------------------------
    style.configure(
        "TCombobox",
        fieldbackground=BG_INPUT, background=BG_HOVER, foreground=FG,
        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
        arrowcolor=FG_DIM, insertcolor=ACCENT,
        selectbackground=BG_INPUT, selectforeground=FG,
        padding=(6, 3), relief="flat", borderwidth=1,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", BG_INPUT), ("disabled", BG_PANEL)],
        foreground=[("readonly", FG), ("disabled", FG_FAINT)],
        selectbackground=[("readonly", BG_INPUT)],
        selectforeground=[("readonly", FG)],
        bordercolor=[("focus", ACCENT), ("hover", "#484f58")],
        arrowcolor=[("disabled", FG_FAINT)],
    )
    # The drop-down list is a plain Tk listbox, not a ttk widget.
    root.option_add("*TCombobox*Listbox.background", BG_PANEL)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", ON_ACCENT)
    root.option_add("*TCombobox*Listbox.font", UI_FONT)
    root.option_add("*TCombobox*Listbox.borderWidth", 0)

    # -- check buttons ------------------------------------------------------
    style.configure(
        "TCheckbutton",
        background=BG, foreground=FG_DIM, focuscolor=BG,
        indicatorcolor=BG_INPUT, font=UI_FONT_SMALL,
    )
    style.map(
        "TCheckbutton",
        background=[("active", BG)],
        foreground=[("active", FG)],
        # The "!selected" entry is not optional: without it clam draws an
        # unchecked box in a near-white default that stands out badly.
        indicatorcolor=[
            ("selected", ACCENT),
            ("pressed", ACCENT_PRESS),
            ("!selected", BG_INPUT),
        ],
    )

    # -- radio buttons ------------------------------------------------------
    style.configure(
        "TRadiobutton",
        background=BG, foreground=FG, focuscolor=BG,
        indicatorcolor=BG_INPUT, font=UI_FONT,
    )
    style.map(
        "TRadiobutton",
        background=[("active", BG)],
        indicatorcolor=[("selected", ACCENT)],
    )

    # -- notebook -----------------------------------------------------------
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
    style.configure(
        "TNotebook.Tab",
        background=BG, foreground=FG_DIM, padding=(16, 6),
        font=UI_FONT_BOLD, borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", BG_PANEL), ("active", BG_HOVER)],
        foreground=[("selected", FG), ("active", FG)],
    )

    # -- progress bar -------------------------------------------------------
    style.configure(
        "Horizontal.TProgressbar",
        background=ACCENT, troughcolor=BG_INPUT,
        bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT,
        thickness=6,
    )

    # -- scrollbars ---------------------------------------------------------
    style.configure(
        "Vertical.TScrollbar",
        background=BG_HOVER, troughcolor=BG, bordercolor=BG,
        arrowcolor=FG_DIM, relief="flat", borderwidth=0, width=10,
    )
    style.map("Vertical.TScrollbar", background=[("active", "#484f58")])
    style.configure(
        "Horizontal.TScrollbar",
        background=BG_HOVER, troughcolor=BG, bordercolor=BG,
        arrowcolor=FG_DIM, relief="flat", borderwidth=0,
    )

    # -- separator ----------------------------------------------------------
    style.configure("TSeparator", background=BORDER)

    return style
