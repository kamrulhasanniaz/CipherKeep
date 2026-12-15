"""Capture the report's figures: one screenshot of each tab.

Run from the project root::

    python docs/make_figures.py

The screenshots are taken from Python rather than from a shell so that the
capture happens in the same DPI context as the application: a separate
DPI-unaware process sees a virtualised screen and produces a zoomed, cropped
image that misrepresents the layout.

Only the client area is captured, so the figures show the interface itself
rather than the window frame.
"""

from __future__ import annotations

import sys
import tempfile
import types
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ui import dpi  # noqa: E402

dpi.enable()          # before tkinter is imported anywhere

import tkinter as tk  # noqa: E402
from PIL import ImageGrab  # noqa: E402

from ui import file_tab as file_tab_module  # noqa: E402
from ui.app import CipherKeepApp  # noqa: E402

FIGURES = PROJECT_ROOT / "docs" / "figures"
SAMPLE = Path(tempfile.mkdtemp(prefix="cipherkeep-figures-"))

# The Files tab pops modal dialogs; they would block a scripted run.
file_tab_module.messagebox = types.SimpleNamespace(
    showinfo=lambda *a, **k: None,
    showerror=lambda *a, **k: None,
)


def sample_file() -> Path:
    """A stand-in "document" to encrypt, so the figure shows real numbers."""
    original = SAMPLE / "quarterly-report.pdf"
    original.write_bytes(b"%PDF-1.4\n" + bytes(range(256)) * 900)
    return original


def fill_text(app: CipherKeepApp) -> None:
    tab = app.text_tab
    tab.input.set_text(
        "Transfer approved. Meet at the old bridge, 23:40.\n"
        "— signed, A."
    )
    tab.key.value = "correct horse battery staple"
    tab.encrypt()


def fill_files(app: CipherKeepApp) -> None:
    from cipherkeep import encrypt_file

    tab = app.file_tab
    original = sample_file()
    sealed = original.with_suffix(".pdf.ck")
    encrypt_file(
        original, sealed, "correct horse battery staple", algorithm="hybrid"
    )

    tab.source.set(str(sealed))
    tab.target.set(str(original))
    tab.key.value = "correct horse battery staple"
    tab.inspect()


def fill_hash(app: CipherKeepApp) -> None:
    tab = app.hash_tab
    tab.mode.set("text")
    tab._switch_mode()
    tab.text_input.set_text("abc")
    tab.algorithm.set("SHA-256")
    tab.compute()
    tab.password.value = "hunter2"
    tab.hash_password()


TABS = (
    (0, "tab-text", fill_text),
    (1, "tab-files", fill_files),
    (2, "tab-hash", fill_hash),
)


def capture(app: tk.Tk) -> "ImageGrab.Image":
    """Grab just the client area, so no title bar appears in the report."""
    app.lift()
    app.attributes("-topmost", True)
    app.update()
    app.after(600, lambda: None)
    app.update()

    x, y = app.winfo_rootx(), app.winfo_rooty()
    width, height = app.winfo_width(), app.winfo_height()
    shot = ImageGrab.grab(
        bbox=(x, y, x + width, y + height), all_screens=True
    )

    app.attributes("-topmost", False)
    return shot


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)

    app = CipherKeepApp()
    app.update()

    for index, name, filler in TABS:
        app.notebook.select(index)
        app.update()
        filler(app)
        app.update_idletasks()
        app.update()

        image = capture(app)
        target = FIGURES / f"{name}.png"
        image.save(target)
        print(f"{target.relative_to(PROJECT_ROOT)}  {image.width}x{image.height}")

    app.destroy()
    print(f"\n{len(TABS)} figures written to {FIGURES.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
