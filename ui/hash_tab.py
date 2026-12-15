"""The Hash tab: one-way digests, keyed digests, and password storage.

Nothing on this tab is reversible.  That is the point of the feature, and the
text under the heading says so, because "hash" and "encrypt" get mixed up
constantly.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from cipherkeep import hashing
from cipherkeep.hashing import (
    OBSOLETE,
    check_password,
    hash_bytes,
    hash_file,
    hash_text,
    hmac_file,
    hmac_hex,
    pbkdf2_password,
    verify,
)

from . import theme
from .widgets import PasswordField, ScrolledText, Section, copy_to_clipboard, human_size


class HashTab(ttk.Frame):
    def __init__(self, master: tk.Misc, status):
        super().__init__(master, style="TFrame", padding=(12, 10, 12, 10))
        self.status = status

        self.mode = tk.StringVar(value="text")
        self.source_path = tk.StringVar()
        self.hmac_key = tk.StringVar()
        self.expected = tk.StringVar()

        self._build()

    # -- construction -------------------------------------------------------

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Source ------------------------------------------------------------
        source = Section(
            self,
            "Source",
            dim_hint="hashing is one-way — a digest cannot be turned back into data",
        )
        source.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        self.grid_rowconfigure(0, weight=1)

        body = source.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        chooser = ttk.Frame(body, style="TFrame")
        chooser.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Radiobutton(chooser, text="Text", value="text", variable=self.mode,
                        command=self._switch_mode).grid(row=0, column=0, padx=(0, 16))
        ttk.Radiobutton(chooser, text="File", value="file", variable=self.mode,
                        command=self._switch_mode).grid(row=0, column=1)
        self.size_hint = ttk.Label(chooser, text="", style="Faint.TLabel")
        self.size_hint.grid(row=0, column=2, padx=(16, 0))

        # Text input
        self.text_input = ScrolledText(body, height=5)
        self.text_input.grid(row=1, column=0, sticky="nsew")

        # File input (hidden until the File radio is chosen)
        self.file_input = ttk.Frame(body, style="TFrame")
        self.file_input.grid_columnconfigure(0, weight=1)
        ttk.Entry(self.file_input, textvariable=self.source_path).grid(
            row=0, column=0, sticky="ew"
        )
        ttk.Button(self.file_input, text="Browse…", style="Ghost.TButton",
                   command=self.browse_file).grid(row=0, column=1, padx=(8, 0))
        ttk.Label(self.file_input,
                  text="The whole file is streamed in 1 MiB blocks, so size is not a problem.",
                  style="Faint.TLabel").grid(row=1, column=0, columnspan=2,
                                             sticky="w", pady=(6, 0))
        self.file_input.grid(row=1, column=0, sticky="nsew")
        self.file_input.grid_remove()

        # Options ----------------------------------------------------------
        options = ttk.Frame(self, style="TFrame")
        options.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        options.grid_columnconfigure(1, weight=1)

        ttk.Label(options, text="Algorithm", style="Dim.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
        )
        self.algorithm = ttk.Combobox(
            options, values=hashing.algorithms(), state="readonly", width=14
        )
        self.algorithm.set(hashing.DEFAULT_HASH)
        self.algorithm.grid(row=0, column=1, sticky="w", pady=(0, 8))
        self.algorithm.bind("<<ComboboxSelected>>", self._on_algorithm_change)

        ttk.Label(options, text="HMAC key (optional)", style="Dim.TLabel").grid(
            row=0, column=2, sticky="w", padx=(24, 12), pady=(0, 8)
        )
        ttk.Entry(options, textvariable=self.hmac_key, width=28).grid(
            row=0, column=3, sticky="ew", pady=(0, 8)
        )

        self.note = ttk.Label(
            options, text="", style="Faint.TLabel", wraplength=760, justify="left"
        )
        self.note.grid(row=1, column=0, columnspan=4, sticky="w")
        self._on_algorithm_change()

        # Actions ----------------------------------------------------------
        actions = ttk.Frame(self, style="TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        ttk.Button(actions, text="Compute digest", style="Accent.TButton",
                   command=self.compute).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(actions, text="Copy", style="Ghost.TButton",
                   command=self.copy_digest).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(actions, text="Clear", style="Ghost.TButton",
                   command=self.clear).grid(row=0, column=2)

        # Digest and password storage, side by side.  Stacked, these two
        # sections alone are taller than this screen can show.
        bottom = ttk.Frame(self, style="TFrame")
        bottom.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        bottom.grid_columnconfigure(0, weight=1, uniform="bottom")
        bottom.grid_columnconfigure(1, weight=1, uniform="bottom")

        result = Section(bottom, "Digest")
        result.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        result.body.grid_columnconfigure(0, weight=1)

        self.digest = ScrolledText(result.body, height=3, readonly=True, wrap="char")
        self.digest.grid(row=0, column=0, sticky="ew")
        self.digest.text.configure(font=theme.MONO_FONT_SMALL)

        verify_row = ttk.Frame(result.body, style="TFrame")
        verify_row.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        verify_row.grid_columnconfigure(1, weight=1)

        ttk.Label(verify_row, text="Compare with", style="Dim.TLabel").grid(
            row=0, column=0, padx=(0, 10)
        )
        ttk.Entry(verify_row, textvariable=self.expected).grid(row=0, column=1, sticky="ew")
        ttk.Button(verify_row, text="Verify", style="Ghost.TButton",
                   command=self.do_verify).grid(row=0, column=2, padx=(8, 0))
        self.verify_result = ttk.Label(verify_row, text="", style="Dim.TLabel")
        self.verify_result.grid(row=0, column=3, padx=(12, 0))

        # Password storage --------------------------------------------------
        passwords = Section(
            bottom,
            "Password storage",
            dim_hint="a salted digest, never the password itself",
        )
        passwords.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        passwords.body.grid_columnconfigure(1, weight=1)

        ttk.Label(passwords.body, text="Password", style="Dim.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=(0, 6)
        )
        self.password = PasswordField(passwords.body, width=24)
        self.password.grid(row=0, column=1, columnspan=3, sticky="ew", pady=(0, 6))

        buttons = ttk.Frame(passwords.body, style="TFrame")
        buttons.grid(row=1, column=0, columnspan=4, sticky="w", pady=(0, 6))
        ttk.Button(buttons, text="Hash password", style="Ghost.TButton",
                   command=self.hash_password).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(buttons, text="Check password", style="Ghost.TButton",
                   command=self.check_stored_password).grid(row=0, column=1, padx=(0, 12))
        self.password_result = ttk.Label(buttons, text="", style="Dim.TLabel")
        self.password_result.grid(row=0, column=2)

        self.record = ScrolledText(passwords.body, height=3, readonly=True, wrap="char")
        self.record.grid(row=2, column=0, columnspan=4, sticky="ew")
        self.record.text.configure(font=theme.MONO_FONT_SMALL)

    # -- mode switching -----------------------------------------------------

    def _switch_mode(self) -> None:
        if self.mode.get() == "file":
            self.text_input.grid_remove()
            self.file_input.grid()
            self.size_hint.configure(text="")
        else:
            self.file_input.grid_remove()
            self.text_input.grid()
            self.size_hint.configure(text="")

    def browse_file(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Choose a file to hash")
        if not path:
            return
        self.source_path.set(path)
        try:
            size = Path(path).stat().st_size
            self.size_hint.configure(text=f"{human_size(size)}")
        except OSError:
            self.size_hint.configure(text="")

    def _on_algorithm_change(self, _event=None) -> None:
        name = self.algorithm.get()
        text = hashing.describe(name)
        if name in OBSOLETE:
            text = f"⚠  {text}"
        self.note.configure(text=text)

    # -- actions ------------------------------------------------------------

    def compute(self) -> None:
        algorithm = self.algorithm.get()
        key = self.hmac_key.get()

        try:
            if self.mode.get() == "file":
                path = self.source_path.get().strip()
                if not path or not Path(path).is_file():
                    self.status.warn("Choose a file to hash.")
                    return
                if key:
                    digest = hmac_file(path, key, algorithm)
                    label = f"HMAC-{algorithm}"
                else:
                    digest = hash_file(path, algorithm)
                    label = algorithm
                subject = Path(path).name
            else:
                data = self.text_input.get_text()
                if not data:
                    self.status.warn("Type something to hash, or switch to File mode.")
                    self.text_input.focus_input()
                    return
                if key:
                    digest = hmac_hex(data.encode("utf-8"), key, algorithm)
                    label = f"HMAC-{algorithm}"
                else:
                    digest = hash_text(data, algorithm)
                    label = algorithm
                subject = f"{len(data):,} characters"
        except ValueError as exc:
            self.status.error(str(exc))
            return
        except OSError as exc:
            self.status.error(f"Could not read the file: {exc}")
            return

        self.digest.set_text(digest)
        self.verify_result.configure(text="")
        kind = "keyed " if key else ""
        self.status.ok(f"{label} {kind}digest of {subject} — {len(digest) * 4} bits.")

    def copy_digest(self) -> None:
        value = self.digest.get_text().strip()
        if not value:
            self.status.warn("Compute a digest first.")
            return
        copy_to_clipboard(self, value)
        self.status.ok("Digest copied to the clipboard.")

    def do_verify(self) -> None:
        actual = self.digest.get_text().strip()
        if not actual:
            self.status.warn("Compute a digest first, then compare it.")
            return
        expected = self.expected.get().strip()
        if not expected:
            self.status.warn("Paste the digest you want to compare against.")
            return

        if verify(expected, actual):
            self.verify_result.configure(text="✔  match", style="OK.TLabel")
            self.status.ok("The digests match — the data is unchanged.")
        else:
            self.verify_result.configure(text="✖  no match", style="Error.TLabel")
            self.status.error("The digests differ — the data has changed.")

    # -- password storage ---------------------------------------------------

    def hash_password(self) -> None:
        value = self.password.value
        if not value:
            self.status.warn("Type a password to hash.")
            self.password.focus_input()
            return
        record = pbkdf2_password(value)
        self.record.set_text(record)
        self.password_result.configure(
            text="stored as a self-describing record", style="Dim.TLabel"
        )
        self.status.ok(
            "Password hashed with PBKDF2-HMAC-SHA256, 600000 iterations. "
            "The password itself was not kept."
        )

    def check_stored_password(self) -> None:
        record = self.record.get_text().strip()
        if not record:
            self.status.warn("Hash a password first.")
            return
        value = self.password.value
        if not value:
            self.status.warn("Type the password to check against the stored record.")
            self.password.focus_input()
            return

        if check_password(value, record):
            self.password_result.configure(text="✔  correct password", style="OK.TLabel")
            self.status.ok("The password matches the stored record.")
        else:
            self.password_result.configure(text="✖  wrong password", style="Error.TLabel")
            self.status.set("The password does not match the stored record.", "warn")

    def clear(self) -> None:
        self.text_input.clear()
        self.digest.clear()
        self.record.clear()
        self.expected.set("")
        self.source_path.set("")
        self.hmac_key.set("")
        self.password.clear()
        self.verify_result.configure(text="")
        self.password_result.configure(text="")
        self.size_hint.configure(text="")
        self.status.info("Cleared.")
