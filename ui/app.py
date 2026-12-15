"""The CipherKeep main window."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import dpi, theme
from .file_tab import FileTab
from .hash_tab import HashTab
from .text_tab import TextTab
from .widgets import StatusBar, work_area

# Wanted size at native resolution.  The window is clamped to the real work
# area at start-up, so these are a preference rather than a guarantee.
WINDOW_WIDTH = 1560
WINDOW_HEIGHT = 940
EDGE_MARGIN = 6            # gap between the window and the work-area edge
MIN_WIDTH = 900
MIN_HEIGHT = 620

ABOUT = (
    "Key (k)  ->  scrypt/PBKDF2  ->  64 bytes  ->  two keys\n"
    "    first 32 bytes: confidentiality      second 32 bytes: integrity\n"
    "Every file gets a fresh random salt, so the same key never\n"
    "produces the same cipher text twice."
)


class CipherKeepApp(tk.Tk):
    """The application window: a header, three tabs, and a status bar."""

    def __init__(self) -> None:
        # Before any window exists: tell Windows to let us draw at native
        # resolution instead of stretching a low-resolution bitmap.
        dpi.enable()

        super().__init__()

        self.title("CipherKeep 1.0  —  Secure Text & File Encryption")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)

        # Stay hidden while the window is measured and placed, so the user
        # never sees it jump from a default position to its final one.
        self.withdraw()

        theme.apply_theme(self)
        self._build()
        self._fit_to_work_area()
        self._bind_shortcuts()

        self.deiconify()

    # -- layout -------------------------------------------------------------

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header -----------------------------------------------------------
        header = ttk.Frame(self, style="TFrame", padding=(16, 12, 16, 8))
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_row = ttk.Frame(header, style="TFrame")
        title_row.grid(row=0, column=0, sticky="w")

        ttk.Label(title_row, text="\U0001f512", style="Title.TLabel").grid(
            row=0, column=0, padx=(0, 10)
        )
        ttk.Label(title_row, text="CipherKeep", style="Title.TLabel").grid(
            row=0, column=1, sticky="w"
        )
        ttk.Label(
            title_row,
            text="v1.0",
            style="Faint.TLabel",
        ).grid(row=0, column=2, sticky="s", padx=(8, 0), pady=(0, 3))

        ttk.Label(
            header,
            text="Text and file encryption · key derivation · hashing",
            style="Sub.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        ttk.Separator(self, orient="horizontal").grid(row=1, column=0, sticky="ew")

        # Status bar is created first so the tabs can be handed a reference.
        self.status = StatusBar(self)
        self.status.info("Ready. Enter a key (k) and choose an operation.")

        # Tabs ---------------------------------------------------------------
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=2, column=0, sticky="nsew", padx=10, pady=(8, 0))

        self.text_tab = TextTab(self.notebook, self.status)
        self.file_tab = FileTab(self.notebook, self.status)
        self.hash_tab = HashTab(self.notebook, self.status)

        self.notebook.add(self.text_tab, text="    Text    ")
        self.notebook.add(self.file_tab, text="    Files    ")
        self.notebook.add(self.hash_tab, text="    Hash    ")

        # Footer -------------------------------------------------------------
        self.status.grid(row=3, column=0, sticky="ew", padx=16, pady=(6, 10))

    def _fit_to_work_area(self) -> None:
        """Size and place the window inside the desktop work area.

        ``winfo_screenheight`` includes the taskbar.  Sizing from it puts the
        bottom of the window -- the buttons, the status bar -- underneath the
        taskbar, where it cannot be clicked.  We ask Windows for the work area
        instead, and subtract the window decorations as well.
        """
        self.update_idletasks()

        left, top, right, bottom = work_area(self)
        desktop_width = right - left
        desktop_height = bottom - top

        # Measure the decorations by parking the window at 0,0 and reading
        # back where the client area actually ended up.
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+0+0")
        self.update_idletasks()
        decoration_width = self.winfo_rootx()
        decoration_height = self.winfo_rooty()

        width = max(
            MIN_WIDTH,
            min(WINDOW_WIDTH, desktop_width - decoration_width - 2 * EDGE_MARGIN),
        )
        height = max(
            MIN_HEIGHT,
            min(WINDOW_HEIGHT, desktop_height - decoration_height - 2 * EDGE_MARGIN),
        )

        x = left + max(0, (desktop_width - width - decoration_width) // 2)
        y = top + max(0, (desktop_height - height - decoration_height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.update_idletasks()

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-Key-1>", lambda _e: self.notebook.select(0))
        self.bind("<Control-Key-2>", lambda _e: self.notebook.select(1))
        self.bind("<Control-Key-3>", lambda _e: self.notebook.select(2))
        self.bind("<Control-Key-q>", lambda _e: self.destroy())
        self.bind("<F1>", lambda _e: self._show_about())

    def _show_about(self) -> None:
        from tkinter import messagebox

        messagebox.showinfo("How CipherKeep derives keys", ABOUT, parent=self)


def main() -> int:
    """Create the window and run the Tk event loop."""
    app = CipherKeepApp()
    app.mainloop()
    return 0
