"""CipherKeep -- entry point.

Run it with::

    python main.py

The application opens a window with three tabs:

    Text   encrypt/decrypt a string, shown as base64
    Files  encrypt/decrypt any file into a .ck container
    Hash   digests, HMACs and password hashing
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make the project importable no matter which directory the script is launched
# from, so `python "E:\Cyber project\main.py"` works as well as a `cd` first.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _fail(message: str) -> int:
    print(f"CipherKeep: {message}", file=sys.stderr)
    return 1


def main() -> int:
    try:
        from ui.app import main as run_app
    except ImportError as exc:                      # pragma: no cover
        return _fail(f"could not load the interface ({exc})")

    try:
        import tkinter  # noqa: F401
    except ImportError:                             # pragma: no cover
        return _fail(
            "tkinter is not available in this Python installation.\n"
            "On Windows, re-run the Python installer and tick 'tcl/tk and IDLE'."
        )

    return run_app()


if __name__ == "__main__":
    raise SystemExit(main())
