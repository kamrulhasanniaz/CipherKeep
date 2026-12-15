# CipherKeep — working notes

Desktop app that encrypts text and files into a private `.ck` container and
decrypts them with a key (*k*), plus a separate hashing tab. Course project for
a cybersecurity module (Option (ii) of the brief).

## Commands

```powershell
python main.py                     # run the app
python -m unittest discover -v     # 20 engine tests, no window
python tests\smoke_gui.py          # 22 GUI tests, opens a window briefly
python docs\make_figures.py        # re-capture the report's screenshots
python docs\make_report.py         # rebuild CipherKeep-Project-Report.pdf
python docs\make_testing_plan.py   # rebuild CipherKeep-Software-Testing-Plan.pdf
```

## Architecture — keep this split

```
cipherkeep/   pure engine.  No tkinter import anywhere.
ui/            pure interface.  No cryptography import anywhere.
```

The GUI calls `cipherkeep`'s public API (`encrypt_bytes`, `decrypt_bytes`,
`encrypt_file`, `decrypt_file`, …) and never touches a cipher directly. Keep it
that way: it is what lets the engine be tested without a display.

## Things that are easy to get wrong here

**The header is associated data.** `container.py` serialises the header to JSON
and passes those exact bytes to the cipher as AAD. When decrypting, the
*original* bytes read from the file must be used — never re-serialise. If
`_serialise` ever stops being deterministic it does not break anything (the raw
bytes are read back), but do not "clean up" the decrypt path to re-serialise.
This is the mechanism behind the brief's "no other application can decrypt it".

**One key is never used for two jobs.** `kdf.split_key` returns an encryption
key and a MAC key. Do not collapse them.

**Wrong key and tampered file raise the same error.** Deliberate. Do not add a
more specific message — it would tell an attacker whether a guessed key was
close.

**The process declares itself DPI aware in `ui/dpi.py`, before Tk starts.** The
development machine is 1920x1080 at 150%. Without that call Windows treats
Python as DPI unaware, tells Tk the screen is 1280x720, and stretches whatever
we draw — text renders soft and every layout measurement is off by 1.5x.
`dpi.enable()` must run before any window exists, so it is the first thing
`CipherKeepApp.__init__` does. `tests/smoke_gui.py` asserts both the awareness
flag and that Tk's reported screen matches the real display mode.

**The window is fitted to the real work area in `app._fit_to_work_area`.**
`winfo_screenheight` includes the taskbar, and sizing from it puts the bottom of
the window — the buttons, the status bar — underneath it. The decoration size
is measured by parking the window at 0,0 and reading back where the client area
landed.

**Text widgets need an explicit small `width`.** Tk's default is 80 characters,
which makes a side-by-side layout request more width than the screen has.
`widgets.ScrolledText` defaults to 28 for this reason.

**base64 must wrap on characters, not words.** There are no spaces in base64, so
`wrap="word"` lets a line run off the edge with no way to scroll to it.

## The written report

`docs/make_report.py` generates `CipherKeep-Project-Report.pdf`. Nothing in it
is hand-written: the prose lives in `build_story`, the three diagrams are drawn
with reportlab shapes so they stay vector-sharp at any zoom, and the interface
figures come from `docs/make_figures.py`. Rebuild the figures before the report
after any interface change, or the report will show an old design.

Headings must use the "H1" / "H2" paragraph styles — `ReportTemplate.
afterFlowable` keys the table of contents off those style names, so a heading
built with an ad-hoc style will be missing from the contents. The document is
built with `multiBuild`, not `build`, because the contents needs a second pass
to learn page numbers.

## Testing conventions

- `tests/test_core.py` — engine only, standard `unittest`, known-answer vectors
  where possible (SHA-256 of "abc", RFC 4231 HMAC).
- `tests/smoke_gui.py` — deliberately *not* named `test_*` so the normal test
  run stays headless. It patches `file_tab.messagebox` to stop modal dialogs
  blocking.
- When adding a tab or a section, run `smoke_gui.py`: its `find_overflow` walk
  catches widgets clipped off the edge of their parent, which is silent at
  runtime and hard to spot in a screenshot.

## Style

Comments explain *why*, not *what* — especially the security decisions, since
this code is also the write-up. Every module has a docstring saying what it is
for.
