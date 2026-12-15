"""Small reusable widgets shared by the three tabs."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import theme


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def human_size(count: int) -> str:
    """Format a byte count the way a file manager would."""
    size = float(count)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def copy_to_clipboard(root: tk.Misc, value: str) -> None:
    """Put text on the system clipboard, replacing anything already there."""
    root.clipboard_clear()
    root.clipboard_append(value)
    root.update_idletasks()


def work_area(root: tk.Misc) -> tuple[int, int, int, int]:
    """The usable desktop rectangle as ``(left, top, right, bottom)``.

    ``winfo_screenheight`` reports the whole screen, taskbar included.  Sizing
    a window from that number puts its bottom edge underneath the taskbar,
    where the user cannot reach it.  Windows will tell us the real work area;
    anywhere else we fall back to the full screen.
    """
    try:
        import ctypes
        from ctypes import wintypes

        SPI_GETWORKAREA = 0x0030
        rect = wintypes.RECT()
        ok = ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETWORKAREA, 0, ctypes.byref(rect), 0
        )
        if ok and rect.right > rect.left and rect.bottom > rect.top:
            return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


# --------------------------------------------------------------------------
# Scrolled text area
# --------------------------------------------------------------------------

class ScrolledText(tk.Frame):
    """A themed :class:`tkinter.Text` with a vertical scrollbar.

    Read-only areas still allow selecting and copying; they simply refuse
    typing, which is what an output pane should do.
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        height: int = 8,
        width: int = 28,
        readonly: bool = False,
        wrap: str = "word",
        font=None,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            background=theme.BG_INPUT,
            highlightthickness=1,
            highlightbackground=theme.BORDER,
            highlightcolor=theme.BORDER,
            borderwidth=0,
        )

        self.text = tk.Text(
            self,
            height=height,
            # A small width keeps the widget from dictating the layout: Tk's
            # default of 80 characters makes a side-by-side arrangement wider
            # than the screen.  Grid weights expand it to the real size.
            width=width,
            wrap=wrap,
            font=font or theme.MONO_FONT,
            background=theme.BG_INPUT,
            foreground=theme.FG,
            insertbackground=theme.ACCENT,
            selectbackground=theme.ACCENT,
            selectforeground=theme.ON_ACCENT,
            relief="flat",
            borderwidth=0,
            padx=10,
            pady=8,
            undo=True,
            maxundo=-1,
            **kwargs,
        )
        self.scrollbar = ttk.Scrollbar(
            self, orient="vertical", command=self.text.yview, style="Vertical.TScrollbar"
        )
        self.text.configure(yscrollcommand=self.scrollbar.set)

        self.text.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._readonly = readonly
        self.set_readonly(readonly)

    # -- state --------------------------------------------------------------

    def set_readonly(self, flag: bool) -> None:
        self._readonly = flag
        self.text.configure(state="disabled" if flag else "normal")

    @property
    def readonly(self) -> bool:
        return self._readonly

    # -- content ------------------------------------------------------------

    def get_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def set_text(self, value: str) -> None:
        was = self._readonly
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        if value:
            self.text.insert("1.0", value)
        self.text.configure(state="disabled" if was else "normal")

    def clear(self) -> None:
        self.set_text("")

    def focus_input(self) -> None:
        self.text.focus_set()


# --------------------------------------------------------------------------
# Key entry
# --------------------------------------------------------------------------

class PasswordField(ttk.Frame):
    """A key (k) entry that masks its contents, with a show/hide toggle."""

    def __init__(self, master: tk.Misc, *, textvariable=None, width: int = 34):
        super().__init__(master, style="TFrame")

        self.entry = ttk.Entry(self, show="●", width=width, textvariable=textvariable)
        self.entry.grid(row=0, column=0, sticky="ew")

        self._visible = False
        self.toggle = ttk.Checkbutton(
            self, text="show", style="TCheckbutton", command=self._toggle
        )
        self.toggle.grid(row=0, column=1, padx=(8, 0))

        self.grid_columnconfigure(0, weight=1)

    def _toggle(self) -> None:
        self._visible = not self._visible
        self.entry.configure(show="" if self._visible else "●")

    @property
    def value(self) -> str:
        return self.entry.get()

    @value.setter
    def value(self, text: str) -> None:
        self.entry.delete(0, "end")
        if text:
            self.entry.insert(0, text)

    def clear(self) -> None:
        self.value = ""

    def focus_input(self) -> None:
        self.entry.focus_set()


# --------------------------------------------------------------------------
# Status bar
# --------------------------------------------------------------------------

class StatusBar(ttk.Frame):
    """One-line message area at the bottom of the window."""

    KINDS = {
        "info": (theme.FG_DIM, "•"),
        "ok": (theme.OK, "✔"),
        "warn": (theme.WARN, "⚠"),
        "error": (theme.ERROR, "✖"),
    }

    def __init__(self, master: tk.Misc):
        super().__init__(master, style="TFrame")

        self._icon = ttk.Label(self, text="•", style="Dim.TLabel")
        self._icon.grid(row=0, column=0, padx=(0, 6))

        self._label = ttk.Label(self, text="Ready.", style="Dim.TLabel", anchor="w")
        self._label.grid(row=0, column=1, sticky="ew")

        self._reset_job: str | None = None
        self.grid_columnconfigure(1, weight=1)

    def set(self, message: str, kind: str = "info", *, reset_after: int | None = 9000) -> None:
        colour, glyph = self.KINDS.get(kind, self.KINDS["info"])
        self._icon.configure(text=glyph, foreground=colour)
        self._label.configure(text=message, foreground=colour)

        if self._reset_job is not None:
            try:
                self.after_cancel(self._reset_job)
            except tk.TclError:
                pass
            self._reset_job = None

        if reset_after:
            self._reset_job = self.after(reset_after, self.clear)

    def clear(self) -> None:
        self._reset_job = None
        self._icon.configure(text="•", foreground=theme.FG_DIM)
        self._label.configure(text="Ready.", foreground=theme.FG_DIM)

    # Convenience wrappers --------------------------------------------------

    def info(self, message: str) -> None:
        self.set(message, "info")

    def ok(self, message: str) -> None:
        self.set(message, "ok")

    def warn(self, message: str) -> None:
        self.set(message, "warn")

    def error(self, message: str) -> None:
        self.set(message, "error", reset_after=None)


# --------------------------------------------------------------------------
# Layout helpers
# --------------------------------------------------------------------------

class Section(ttk.Frame):
    """A titled block: a heading, an optional hint, then a body frame.

    Grid the section itself for layout, and put its contents in ``.body``.
    """

    def __init__(self, parent: tk.Misc, title: str, *, dim_hint: str = ""):
        super().__init__(parent, style="TFrame")
        self.grid_columnconfigure(0, weight=1)

        header = ttk.Frame(self, style="TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(header, text=title, style="Bold.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        if dim_hint:
            ttk.Label(header, text=dim_hint, style="Dim.TLabel").grid(
                row=0, column=1, sticky="w", padx=(10, 0)
            )

        self.body = ttk.Frame(self, style="TFrame")
        self.body.grid(row=1, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)


def field_row(parent: tk.Misc, row: int, label: str, widget: tk.Widget, *, hint: str = "") -> None:
    """Add a ``label: widget`` row to a two-column grid."""
    ttk.Label(parent, text=label, style="Dim.TLabel").grid(
        row=row, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
    )
    widget.grid(row=row, column=1, sticky="ew", pady=(0, 8))
    if hint:
        ttk.Label(parent, text=hint, style="Faint.TLabel").grid(
            row=row, column=2, sticky="w", padx=(10, 0), pady=(0, 8)
        )
    parent.grid_columnconfigure(1, weight=1)
