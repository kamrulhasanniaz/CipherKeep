"""The Files tab: encrypt or decrypt any file on disk."""

from __future__ import annotations

import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from cipherkeep import (
    CipherKeepError,
    decrypt_file,
    encrypt_file,
    peek_header,
    suggested_output,
    summarise_header,
)

from . import labels
from .widgets import PasswordField, ScrolledText, human_size


class FileTab(ttk.Frame):
    def __init__(self, master: tk.Misc, status):
        super().__init__(master, style="TFrame", padding=(12, 10, 12, 10))
        self.status = status

        self.source = tk.StringVar()
        self.target = tk.StringVar()
        self._last_target: str | None = None

        self._build()

    # -- construction -------------------------------------------------------

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Paths ------------------------------------------------------------
        paths = ttk.Frame(self, style="TFrame")
        paths.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        paths.grid_columnconfigure(1, weight=1)

        ttk.Label(paths, text="Source file", style="Dim.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
        )
        ttk.Entry(paths, textvariable=self.source).grid(
            row=0, column=1, sticky="ew", pady=(0, 8)
        )
        ttk.Button(paths, text="Browse…", style="Ghost.TButton",
                   command=self.browse_source).grid(row=0, column=2, padx=(8, 0), pady=(0, 8))

        ttk.Label(paths, text="Output file", style="Dim.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
        )
        ttk.Entry(paths, textvariable=self.target).grid(
            row=1, column=1, sticky="ew", pady=(0, 8)
        )
        ttk.Button(paths, text="Browse…", style="Ghost.TButton",
                   command=self.browse_target).grid(row=1, column=2, padx=(8, 0), pady=(0, 8))

        ttk.Label(paths, text="Any file type is accepted — images, documents, archives, binaries.",
                  style="Faint.TLabel").grid(row=2, column=1, sticky="w")

        # Key and algorithm ------------------------------------------------
        options = ttk.Frame(self, style="TFrame")
        options.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        options.grid_columnconfigure(1, weight=1)

        ttk.Label(options, text="Key (k)", style="Dim.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
        )
        self.key = PasswordField(options, width=40)
        self.key.grid(row=0, column=1, columnspan=3, sticky="ew", pady=(0, 8))

        ttk.Label(options, text="Cipher", style="Dim.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 8)
        )
        self.cipher = ttk.Combobox(options, values=labels.algo_values(), state="readonly")
        self.cipher.current(0)
        self.cipher.grid(row=1, column=1, sticky="ew", pady=(0, 8))

        ttk.Label(options, text="Key derivation", style="Dim.TLabel").grid(
            row=1, column=2, sticky="w", padx=(16, 12), pady=(0, 8)
        )
        self.kdf = ttk.Combobox(options, values=labels.kdf_values(), state="readonly", width=26)
        self.kdf.current(0)
        self.kdf.grid(row=1, column=3, sticky="ew", pady=(0, 8))

        # Actions ----------------------------------------------------------
        actions = ttk.Frame(self, style="TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        ttk.Button(actions, text="Encrypt ▸", style="Accent.TButton",
                   command=self.encrypt).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(actions, text="◂ Decrypt", command=self.decrypt).grid(
            row=0, column=1, padx=(0, 8)
        )
        ttk.Button(actions, text="Inspect header", style="Ghost.TButton",
                   command=self.inspect).grid(row=0, column=2, padx=(0, 8))
        self.open_button = ttk.Button(actions, text="Open folder", style="Ghost.TButton",
                                      command=self.open_folder, state="disabled")
        self.open_button.grid(row=0, column=3, padx=(0, 8))
        ttk.Button(actions, text="Clear", style="Ghost.TButton",
                   command=self.clear).grid(row=0, column=4)

        # Determinate and empty by default.  An indeterminate bar draws a
        # starting block even at value 0, so it looks half-finished before the
        # user has done anything.
        self.progress = ttk.Progressbar(
            self, style="Horizontal.TProgressbar", mode="determinate", value=0
        )
        self.progress.grid(row=3, column=0, sticky="ew", pady=(0, 12))

        # Details ----------------------------------------------------------
        details = ttk.Frame(self, style="TFrame")
        details.grid(row=4, column=0, sticky="nsew")
        details.grid_columnconfigure(0, weight=1)
        details.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(4, weight=1)

        ttk.Label(details, text="Details", style="Bold.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.details = ScrolledText(details, height=9, readonly=True)
        self.details.grid(row=1, column=0, sticky="nsew")
        self.details.set_text(
            "Choose a source file to begin.\n\n"
            "Encrypting adds the .ck extension.  Decrypting restores the original\n"
            "name recorded inside the container."
        )

    # -- helpers ------------------------------------------------------------

    def _algo(self) -> str:
        return labels.algo_id(self.cipher.get())

    def _kdf(self) -> str:
        return labels.kdf_id(self.kdf.get())

    def _show(self, text: str) -> None:
        self.details.set_text(text)

    def _set_busy(self, busy: bool) -> None:
        """Animate the progress bar while an operation runs.

        Stopping an indeterminate bar leaves a coloured stub at its left end,
        which reads as "half finished".  A determinate bar parked at zero is
        just an empty trough, which is the honest picture when nothing is
        happening.
        """
        if busy:
            self.progress.configure(mode="indeterminate")
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.configure(mode="determinate", value=0)
        self.update_idletasks()

    # -- file pickers -------------------------------------------------------

    def browse_source(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Choose a file",
            filetypes=[
                ("CipherKeep containers", "*.ck"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.source.set(path)
            self._autofill_output()

    def browse_target(self) -> None:
        current = self.target.get()
        encrypting = not (self.source.get() or "").lower().endswith(".ck")
        if encrypting:
            path = filedialog.asksaveasfilename(
                parent=self,
                title="Save encrypted file as",
                defaultextension=".ck",
                initialfile=Path(current).name if current else "",
                filetypes=[("CipherKeep containers", "*.ck"), ("All files", "*.*")],
            )
        else:
            path = filedialog.asksaveasfilename(
                parent=self,
                title="Save decrypted file as",
                initialfile=Path(current).name if current else "",
                filetypes=[("All files", "*.*")],
            )
        if path:
            self.target.set(path)

    def _autofill_output(self) -> None:
        source = self.source.get()
        if not source:
            return
        encrypting = not source.lower().endswith(".ck")
        self.target.set(suggested_output(source, encrypting=encrypting))

        path = Path(source)
        if path.is_file():
            self._show(
                f"File       : {path.name}\n"
                f"Size       : {human_size(path.stat().st_size)}\n"
                f"Detected   : {'not yet encrypted — ready to encrypt' if encrypting else 'CipherKeep container — ready to decrypt'}\n\n"
                f"Enter a key (k) and press "
                f"{'Encrypt' if encrypting else 'Decrypt'}."
            )

    # -- actions ------------------------------------------------------------

    def encrypt(self) -> None:
        source, target = self.source.get().strip(), self.target.get().strip()
        if not source:
            self.status.warn("Choose a source file first.")
            return
        if not target:
            self.status.warn("Choose where to write the encrypted file.")
            return
        if not Path(source).is_file():
            self.status.error(f"No such file: {source}")
            return

        key = self.key.value
        if not key:
            self.status.warn("Enter a key (k) first.")
            self.key.focus_input()
            return

        self._set_busy(True)
        try:
            result = encrypt_file(
                source, target, key, algorithm=self._algo(), kdf=self._kdf()
            )
        except CipherKeepError as exc:
            self.status.error(f"Encryption failed: {exc}")
            return
        except (OSError, ValueError) as exc:
            self.status.error(f"Could not encrypt: {exc}")
            return
        finally:
            self._set_busy(False)

        self._last_target = result.target
        self.open_button.configure(state="normal")
        self._show(
            f"Encrypted successfully.\n\n"
            f"Source     : {result.source}\n"
            f"Output     : {result.target}\n"
            f"Cipher     : {result.algorithm}\n"
            f"KDF        : {result.kdf}\n"
            f"Input size : {human_size(result.input_size)}\n"
            f"Output size: {human_size(result.output_size)}  "
            f"({result.ratio:.2f}×)\n\n"
            f"The original data can only be recovered with the same key (k).\n"
            f"Without it the contents are computationally unreachable."
        )
        self.status.ok(
            f"Encrypted {Path(source).name} → {Path(result.target).name}"
        )
        messagebox.showinfo(
            "Encryption complete",
            f"{Path(source).name} was encrypted.\n\nSaved to:\n{result.target}",
            parent=self,
        )

    def decrypt(self) -> None:
        source, target = self.source.get().strip(), self.target.get().strip()
        if not source:
            self.status.warn("Choose the .ck container to open.")
            return
        if not Path(source).is_file():
            self.status.error(f"No such file: {source}")
            return

        key = self.key.value
        if not key:
            self.status.warn("Enter the key (k) that was used to encrypt.")
            self.key.focus_input()
            return

        if not target:
            target = suggested_output(source, encrypting=False)
            self.target.set(target)

        self._set_busy(True)
        try:
            result = decrypt_file(source, target, key)
        except CipherKeepError as exc:
            self.status.error(f"Could not open it: {exc}")
            self._show(
                f"Decryption failed.\n\n{exc}\n\n"
                f"Either the key (k) is wrong, or the file has been modified.\n"
                f"CipherKeep cannot tell the two apart, and does not try to —\n"
                f"that would leak information to an attacker."
            )
            return
        except (OSError, ValueError) as exc:
            self.status.error(f"Could not decrypt: {exc}")
            return
        finally:
            self._set_busy(False)

        self._last_target = result.target
        self.open_button.configure(state="normal")
        self._show(
            f"Decrypted successfully.\n\n"
            f"Container  : {result.source}\n"
            f"Restored   : {result.target}\n"
            f"Cipher     : {result.algorithm}\n"
            f"KDF        : {result.kdf}\n"
            f"Output size: {human_size(result.output_size)}\n\n"
            f"Header read from the container:\n"
            f"{summarise_header(result.header)}"
        )
        self.status.ok(f"Decrypted → {Path(result.target).name}")
        messagebox.showinfo(
            "Decryption complete",
            f"Restored the original file.\n\nSaved to:\n{result.target}",
            parent=self,
        )

    def inspect(self) -> None:
        source = self.source.get().strip()
        if not source or not Path(source).is_file():
            self.status.warn("Choose a .ck container to inspect.")
            return
        try:
            header = peek_header(source)
        except CipherKeepError as exc:
            self.status.error(f"Not a readable container: {exc}")
            return
        except OSError as exc:
            self.status.error(f"Could not read the file: {exc}")
            return

        self._show(
            "Container header (no key needed — the header is readable but\n"
            "authenticated, so any edit to it will break decryption):\n\n"
            f"{summarise_header(header)}"
        )
        self.status.info("Header read. No key was required.")

    def open_folder(self) -> None:
        if not self._last_target:
            return
        folder = Path(self._last_target).parent
        try:
            if hasattr(os, "startfile"):
                os.startfile(str(folder))          # Windows
            else:
                messagebox.showinfo("Folder", str(folder), parent=self)
        except OSError as exc:
            messagebox.showerror("Could not open folder", str(exc), parent=self)

    def clear(self) -> None:
        self.source.set("")
        self.target.set("")
        self.key.clear()
        self._last_target = None
        self.open_button.configure(state="disabled")
        self._show("Cleared. Choose a source file to begin.")
        self.status.info("Cleared.")
