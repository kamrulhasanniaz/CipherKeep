"""Manual smoke test for the GUI.

Unlike the unit tests this one builds the real window and drives the real
buttons.  It is deliberately *not* named ``test_*`` so the normal test run
stays headless; run it by hand with::

    python tests/smoke_gui.py

It opens a window, exercises all three tabs, prints a report, and closes.
"""

from __future__ import annotations

import sys
import tempfile
import types
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ui import dpi                                  # noqa: E402
from ui import file_tab as file_tab_module          # noqa: E402
from ui.app import CipherKeepApp                   # noqa: E402
from ui.widgets import work_area                    # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def _physical_screen() -> tuple[int, int]:
    """The real display mode, readable even from a DPI-unaware process.

    ``EnumDisplaySettings`` reports the actual pixels of the panel, whereas
    ``GetSystemMetrics`` and Tk both report a virtualised size to a process
    that has not declared itself DPI aware -- which is exactly the difference
    this test needs to see.
    """
    if sys.platform != "win32":
        return 0, 0

    import ctypes
    from ctypes import wintypes

    class DEVMODEW(ctypes.Structure):
        _fields_ = [
            ("dmDeviceName", wintypes.WCHAR * 32),
            ("dmSpecVersion", wintypes.WORD),
            ("dmDriverVersion", wintypes.WORD),
            ("dmSize", wintypes.WORD),
            ("dmDriverExtra", wintypes.WORD),
            ("dmFields", wintypes.DWORD),
            # Union of the printer and display layouts; both are 16 bytes.
            ("dmOrientation", wintypes.SHORT),
            ("dmPaperSize", wintypes.SHORT),
            ("dmPaperLength", wintypes.SHORT),
            ("dmPaperWidth", wintypes.SHORT),
            ("dmScale", wintypes.SHORT),
            ("dmCopies", wintypes.SHORT),
            ("dmDefaultSource", wintypes.SHORT),
            ("dmPrintQuality", wintypes.SHORT),
            ("dmColor", wintypes.SHORT),
            ("dmDuplex", wintypes.SHORT),
            ("dmYResolution", wintypes.SHORT),
            ("dmTTOption", wintypes.SHORT),
            ("dmCollate", wintypes.SHORT),
            ("dmFormName", wintypes.WCHAR * 32),
            ("dmLogPixels", wintypes.WORD),
            ("dmBitsPerPel", wintypes.DWORD),
            ("dmPelsWidth", wintypes.DWORD),
            ("dmPelsHeight", wintypes.DWORD),
            ("dmDisplayFlags", wintypes.DWORD),
            ("dmDisplayFrequency", wintypes.DWORD),
            ("dmICMMethod", wintypes.DWORD),
            ("dmICMIntent", wintypes.DWORD),
            ("dmMediaType", wintypes.DWORD),
            ("dmDitherType", wintypes.DWORD),
            ("dmReserved1", wintypes.DWORD),
            ("dmReserved2", wintypes.DWORD),
            ("dmPanningWidth", wintypes.DWORD),
            ("dmPanningHeight", wintypes.DWORD),
        ]

    ENUM_CURRENT_SETTINGS = -1
    devmode = DEVMODEW()
    devmode.dmSize = ctypes.sizeof(DEVMODEW)
    ok = ctypes.windll.user32.EnumDisplaySettingsW(
        None, ENUM_CURRENT_SETTINGS, ctypes.byref(devmode)
    )
    return (devmode.dmPelsWidth, devmode.dmPelsHeight) if ok else (0, 0)


def find_overflow(widget, trail: str = "") -> list[str]:
    """Names of widgets that extend past the edge of their container."""
    problems: list[str] = []
    container = widget.master

    if container is not None and widget.winfo_ismapped() and container.winfo_ismapped():
        right = widget.winfo_x() + widget.winfo_width() - container.winfo_width()
        bottom = widget.winfo_y() + widget.winfo_height() - container.winfo_height()
        name = trail or widget.winfo_class()
        if right > 1:
            problems.append(f"{name} is {right}px past the right edge")
        if bottom > 1:
            problems.append(f"{name} is {bottom}px past the bottom edge")

    for child in widget.winfo_children():
        problems.extend(find_overflow(child, f"{trail}/{child.winfo_class()}".lstrip("/")))
    return problems


def check(label: str, condition: bool, detail: str = "") -> None:
    if condition:
        PASSED.append(label)
        print(f"  PASS  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}  {detail}")


def main() -> int:
    # Silence the modal dialogs the Files tab would otherwise block on.
    file_tab_module.messagebox = types.SimpleNamespace(
        showinfo=lambda *a, **k: None,
        showerror=lambda *a, **k: None,
    )

    app = CipherKeepApp()
    app.update()

    # -- Text tab ----------------------------------------------------------
    print("\nText tab")
    text = app.text_tab
    text.input.set_text("Attack at dawn — অআই")
    text.key.value = "correct horse battery staple"
    text.encrypt()
    app.update()
    cipher = text.output.get_text()
    check("encrypt produced output", bool(cipher))
    check("output is base64", all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=\n" for c in cipher))

    text.input.set_text(cipher)
    text.decrypt()
    app.update()
    check("round trip recovers the text",
          text.output.get_text() == "Attack at dawn — অআই",
          repr(text.output.get_text()))

    # wrong key
    text.input.set_text(cipher)
    text.key.value = "the wrong key"
    text.decrypt()
    app.update()
    check("wrong key is refused", "Could not open it" in text.status._label.cget("text"))

    # -- Files tab ---------------------------------------------------------
    print("\nFiles tab")
    files = app.file_tab
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        payload = bytes(range(256)) * 400          # 102400 bytes of binary
        original = folder / "evidence.bin"
        original.write_bytes(payload)

        sealed = folder / "evidence.bin.ck"
        files.source.set(str(original))
        files.target.set(str(sealed))
        files.key.value = "file key"
        files.encrypt()
        app.update()
        check("container written", sealed.is_file())
        check("container is larger than plaintext", sealed.stat().st_size > len(payload))

        restored = folder / "restored.bin"
        files.source.set(str(sealed))
        files.target.set(str(restored))
        files.decrypt()
        app.update()
        check("file round trip is byte-identical",
              restored.is_file() and restored.read_bytes() == payload)

        files.inspect()
        app.update()
        check("inspect reads the header without a key",
              "evidence.bin" in files.details.get_text())

    # -- Hash tab ----------------------------------------------------------
    print("\nHash tab")
    hashes = app.hash_tab
    hashes.mode.set("text")
    hashes._switch_mode()
    hashes.text_input.set_text("abc")
    hashes.algorithm.set("SHA-256")
    hashes.compute()
    app.update()
    expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    check("SHA-256 known vector", hashes.digest.get_text().strip() == expected,
          hashes.digest.get_text().strip())

    hashes.expected.set(expected)
    hashes.do_verify()
    app.update()
    check("verify reports a match", "match" in hashes.verify_result.cget("text"))

    hashes.password.value = "hunter2"
    hashes.hash_password()
    app.update()
    check("password record produced", hashes.record.get_text().startswith("pbkdf2_sha256$"))
    hashes.check_stored_password()
    app.update()
    check("correct password accepted", "correct" in hashes.password_result.cget("text"))

    hashes.password.value = "hunter3"
    hashes.check_stored_password()
    app.update()
    check("wrong password rejected", "wrong" in hashes.password_result.cget("text"))

    # -- Tabs --------------------------------------------------------------
    print("\nWindow")
    check("three tabs present", len(app.notebook.tabs()) == 3)
    check("status bar is live", bool(app.status._label.cget("text")))

    # The target machine is a 1280x720 display at 150% scaling, so roughly
    # 1280x672 is usable.  If the natural height of the content ever exceeds
    # that, Tk silently clips the bottom of the window -- exactly the bug this
    # check exists to catch.
    # On a scaled display an unaware process gets a make-believe screen size
    # and has its output stretched to fit the real panel, so everything is
    # soft.  Tk should be reporting the true resolution.
    physical_width, physical_height = _physical_screen()
    if physical_width:
        check("process is DPI aware",
              dpi.awareness() > 0,
              "text will be stretched and blurry")
        check(f"Tk sees the real screen ({physical_width}x{physical_height})",
              (app.winfo_screenwidth(), app.winfo_screenheight())
              == (physical_width, physical_height),
              f"Tk sees {app.winfo_screenwidth()}x{app.winfo_screenheight()}")

    app.update_idletasks()
    left, top, right, bottom = work_area(app)
    client_bottom = app.winfo_rooty() + app.winfo_height()
    client_right = app.winfo_rootx() + app.winfo_width()

    # Sizing from winfo_screenheight puts the bottom of the window under the
    # taskbar; these two checks are what catch that.
    check("window bottom clears the taskbar",
          client_bottom <= bottom,
          f"client ends at y={client_bottom}, work area ends at y={bottom}")
    check("window right edge is on screen",
          client_right <= right,
          f"client ends at x={client_right}, work area ends at x={right}")

    # If a tab's content is larger than the space it is given, Tk clips it
    # silently -- no scrollbar, no warning, just missing buttons.  Walking the
    # tree for widgets that stick out past their parent is the only reliable
    # way to catch that; a screenshot cannot tell you which widget it was.
    for index, name in enumerate(("Text", "Files", "Hash")):
        app.notebook.select(index)
        app.update_idletasks()
        problems = find_overflow(app)
        check(f"{name} tab: no widget overflows its parent",
              not problems, "; ".join(dict.fromkeys(problems)))

    app.destroy()

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
    for name in FAILED:
        print(f"  - {name}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
