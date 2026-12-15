"""Tell Windows that this process draws its own high-DPI output.

Without this, a Python process on a scaled display is treated as
"DPI unaware".  Windows then pretends the screen is smaller than it is --
1280x720 instead of 1920x1080 at 150% -- and stretches whatever we draw to
fill the real panel.  Text comes out soft, and Tk is told the wrong screen
size, so a window sized from it lands in the wrong place.

Calling :func:`enable` once, before any window exists, lets us draw at native
resolution.  Tk then reports the true screen size and scales point-sized fonts
by the real DPI, so the result is crisp.

Every function here is a no-op off Windows.
"""

from __future__ import annotations

import sys

# GetProcessDpiAwareness returns one of these.
UNAWARE = 0
SYSTEM_AWARE = 1
PER_MONITOR_AWARE = 2

S_OK = 0

_enabled = False


def awareness() -> int:
    """How Windows currently classifies this process, or -1 if unknown."""
    if sys.platform != "win32":
        return -1
    import ctypes

    try:
        value = ctypes.c_int()
        ctypes.windll.shcore.GetProcessDpiAwareness(None, ctypes.byref(value))
        return value.value
    except Exception:
        return -1


def enable() -> bool:
    """Make this process DPI aware.  True if it now is.

    Safe to call more than once, and safe to call after a previous failure.
    """
    global _enabled
    if _enabled:
        return True
    if sys.platform != "win32":
        _enabled = True
        return False

    import ctypes

    # Already aware -- usually because the interpreter's manifest said so.
    # Calling the setters again returns E_ACCESSDENIED, so check first.
    if awareness() > UNAWARE:
        _enabled = True
        return True

    # Windows 8.1 and newer.  System awareness, not per-monitor: Tk does not
    # handle WM_DPICHANGED, so promising per-monitor support would leave the
    # window wrongly sized after a drag between displays.
    shcore = getattr(ctypes.windll, "shcore", None)
    if shcore is not None:
        try:
            if shcore.SetProcessDpiAwareness(SYSTEM_AWARE) == S_OK:
                _enabled = True
                return True
        except Exception:
            pass

    # Windows Vista and 7 fallback.
    try:
        if ctypes.windll.user32.SetProcessDPIAware():
            _enabled = True
            return True
    except Exception:
        pass

    return False
