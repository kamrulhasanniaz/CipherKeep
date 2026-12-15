"""The Text tab: encrypt a string, get base64; paste base64, get the string.

Laid out as two columns -- input on the left, result on the right -- because
horizontal space is plentiful here while vertical space is not.
"""

from __future__ import annotations

import base64
import binascii
import tkinter as tk
from tkinter import ttk

from cipherkeep import CipherKeepError, decrypt_bytes, encrypt_bytes

from . import labels
from .widgets import PasswordField, ScrolledText, Section, copy_to_clipboard

LINE_WIDTH = 76


class TextTab(ttk.Frame):
    def __init__(self, master: tk.Misc, status):
        super().__init__(master, style="TFrame", padding=(12, 10, 12, 10))
        self.status = status
        self._build()

    # -- construction -------------------------------------------------------

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Key and algorithm --------------------------------------------------
        options = ttk.Frame(self, style="TFrame")
        options.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        options.grid_columnconfigure(1, weight=1)
        options.grid_columnconfigure(3, weight=1)

        ttk.Label(options, text="Key (k)", style="Dim.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=(0, 6)
        )
        self.key = PasswordField(options, width=36)
        self.key.grid(row=0, column=1, columnspan=3, sticky="ew", pady=(0, 6))

        ttk.Label(options, text="Cipher", style="Dim.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 10)
        )
        self.cipher = ttk.Combobox(options, values=labels.algo_values(), state="readonly")
        self.cipher.current(0)
        self.cipher.grid(row=1, column=1, sticky="ew")
        self.cipher.bind("<<ComboboxSelected>>", self._on_cipher_change)

        ttk.Label(options, text="Key derivation", style="Dim.TLabel").grid(
            row=1, column=2, sticky="w", padx=(16, 10)
        )
        self.kdf = ttk.Combobox(options, values=labels.kdf_values(), state="readonly")
        self.kdf.current(0)
        self.kdf.grid(row=1, column=3, sticky="ew")

        # Input and result, side by side -------------------------------------
        panes = ttk.Frame(self, style="TFrame")
        panes.grid(row=1, column=0, sticky="nsew")
        panes.grid_columnconfigure(0, weight=1, uniform="pane")
        panes.grid_columnconfigure(1, weight=1, uniform="pane")
        panes.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        entry = Section(panes, "Input",
                        dim_hint="plain text to protect · or cipher text to open")
        entry.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.input = ScrolledText(entry.body, height=8)
        self.input.grid(row=0, column=0, sticky="nsew")
        entry.body.grid_columnconfigure(0, weight=1)
        entry.body.grid_rowconfigure(0, weight=1)

        out = Section(panes, "Result",
                      dim_hint="base64 of a .ck container")
        out.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        # wrap="char": base64 has no spaces, so word wrapping would let a
        # single line run off the right edge with no way to scroll to it.
        self.output = ScrolledText(out.body, height=8, readonly=True, wrap="char")
        self.output.grid(row=0, column=0, sticky="nsew")
        out.body.grid_columnconfigure(0, weight=1)
        out.body.grid_rowconfigure(0, weight=1)

        # Actions -------------------------------------------------------------
        actions = ttk.Frame(self, style="TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        actions.grid_columnconfigure(5, weight=1)

        ttk.Button(actions, text="Encrypt ▸", style="Accent.TButton",
                   command=self.encrypt).grid(row=0, column=0, padx=(0, 7))
        ttk.Button(actions, text="◂ Decrypt", command=self.decrypt).grid(
            row=0, column=1, padx=(0, 7)
        )
        ttk.Button(actions, text="Clear", style="Ghost.TButton",
                   command=self.clear).grid(row=0, column=2, padx=(0, 7))
        ttk.Button(actions, text="Copy result", style="Ghost.TButton",
                   command=self.copy_result).grid(row=0, column=3, padx=(0, 7))
        ttk.Button(actions, text="Result → input", style="Ghost.TButton",
                   command=self.result_to_input).grid(row=0, column=4)

        self.cipher_note = ttk.Label(actions, text="", style="Faint.TLabel",
                                     justify="right", anchor="e")
        self.cipher_note.grid(row=0, column=5, sticky="e", padx=(12, 0))
        self._on_cipher_change()

        self.input.focus_input()

    # -- helpers ------------------------------------------------------------

    def _on_cipher_change(self, _event=None) -> None:
        self.cipher_note.configure(
            text=labels.ALGO_NOTES.get(labels.algo_id(self.cipher.get()), "")
        )

    def _selected(self) -> tuple[str, str]:
        return labels.algo_id(self.cipher.get()), labels.kdf_id(self.kdf.get())

    # -- actions ------------------------------------------------------------

    def encrypt(self) -> None:
        text = self.input.get_text()
        if not text:
            self.status.warn("Nothing to encrypt — the input is empty.")
            self.input.focus_input()
            return

        key = self.key.value
        if not key:
            self.status.warn("Enter a key (k) first.")
            self.key.focus_input()
            return

        algorithm, kdf = self._selected()
        try:
            blob = encrypt_bytes(
                text.encode("utf-8"), key,
                algorithm=algorithm, kdf=kdf, filename="text.txt",
            )
        except CipherKeepError as exc:
            self.status.error(f"Encryption failed: {exc}")
            return
        except ValueError as exc:
            self.status.error(str(exc))
            return

        armoured = base64.b64encode(blob).decode("ascii")
        self.output.set_text("\n".join(
            armoured[i:i + LINE_WIDTH] for i in range(0, len(armoured), LINE_WIDTH)
        ))
        self.status.ok(
            f"Encrypted {len(text):,} characters with {algorithm} "
            f"({len(blob):,} bytes)."
        )

    def decrypt(self) -> None:
        raw = "".join(self.input.get_text().split())
        if not raw:
            self.status.warn("Paste the cipher text into the input box first.")
            self.input.focus_input()
            return

        key = self.key.value
        if not key:
            self.status.warn("Enter the key (k) that was used to encrypt.")
            self.key.focus_input()
            return

        try:
            blob = base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError):
            self.status.error(
                "The input is not valid base64 — paste the whole cipher "
                "text, including the final line."
            )
            return

        try:
            result = decrypt_bytes(blob, key)
        except CipherKeepError as exc:
            self.status.error(f"Could not open it: {exc}")
            return
        except ValueError as exc:
            self.status.error(str(exc))
            return

        self.output.set_text(result.data.decode("utf-8", errors="replace"))
        self.status.ok(
            f"Decrypted {len(result.data):,} bytes using {result.header.get('algo')}."
        )

    def clear(self) -> None:
        self.input.clear()
        self.output.clear()
        self.key.clear()
        self.status.info("Cleared.")
        self.input.focus_input()

    def copy_result(self) -> None:
        value = self.output.get_text()
        if not value:
            self.status.warn("There is nothing in the result box to copy.")
            return
        copy_to_clipboard(self, value)
        self.status.ok("Result copied to the clipboard.")

    def result_to_input(self) -> None:
        value = self.output.get_text()
        if not value:
            self.status.warn("There is nothing in the result box to move.")
            return
        self.input.set_text(value)
        self.output.clear()
        self.status.info("Result moved into the input box.")
