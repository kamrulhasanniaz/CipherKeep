# CipherKeep

**Seal text and files into one file that only the right key opens.**

CipherKeep is a Python desktop application that encrypts a message, or any file
of any format, into a private `.ck` container — and decrypts it only when the
correct key (*k*) is supplied. A second tab provides hashing on its own: ten
digest algorithms, keyed digests, and correct password storage.

The name is the design. A *keep* is the innermost tower of a castle, where what
matters is kept and nothing else can reach it. This one holds ciphertext, and the
container format is the project's own: **no other application can open it, even
when it is given the right key.**

| | |
|---|---|
| **Ciphers** | AES-256-GCM (the default), a from-scratch SHA-256 stream cipher, or both layered |
| **Key (k)** | scrypt or PBKDF2 with a fresh 32-byte salt per file, split into an encryption key and an independent MAC key |
| **Container** | `CIPK` magic + header length + JSON header + ciphertext, with the header authenticated as associated data |
| **Hashing** | MD5, SHA-1, SHA-2, SHA-3 and BLAKE2 — plain, keyed, and salted PBKDF2 password records |
| **Tests** | 20 engine tests and 22 checks that drive the real window — 42 / 42 passing |
| **Written for** | Option (ii) of the cybersecurity module brief, plus the CSE-453 software testing plan |

**Authors:** Maroful Islam (20234103075) and Kamrul Hasan Niaz (20234103074),
Department of CSE, Bangladesh University of Business and Technology (BUBT).

---

## 1. Running it

**Requirements**

| | |
|---|---|
| Python | 3.10 or newer (developed on 3.14) |
| `cryptography` | for AES-256-GCM and the key-derivation functions |
| `tkinter` | for the interface — bundled with Python on Windows |

```powershell
git clone <repository-url>
cd CipherKeep
python -m pip install -r requirements.txt
python main.py
```

Or just double-click **`run.bat`**.

**Run the tests**

```powershell
python -m unittest discover -v     # 20 engine tests, no window
python tests\smoke_gui.py          # 22 GUI tests, opens a window briefly
```

**Rebuild the written report**

```powershell
python docs\make_figures.py        # re-capture the interface screenshots
python docs\make_report.py         # rebuild CipherKeep-Project-Report.pdf
python docs\make_testing_plan.py   # rebuild CipherKeep-Software-Testing-Plan.pdf
```

Run the figures first whenever the interface has changed, so the report shows
the current design rather than an old one.

---

## 2. The interface

Three tabs, laid out to fit the screen without clipping.

The process declares itself DPI aware before any window is created
(`ui/dpi.py`). Without that, Windows treats Python as DPI unaware on a scaled
display: it tells Tk the screen is 1280x720 instead of 1920x1080 at 150%, and
stretches the rendered image to fit the panel — so all the text comes out soft
and the window is sized against the wrong numbers. With awareness enabled the
interface draws at native resolution and point-sized fonts scale by the real
DPI, so the result is crisp.

**Text** — type or paste a message, enter the key, press *Encrypt*. The result
is the base64 of a complete `.ck` container; paste one back and press
*Decrypt* to recover the message. Input and result sit side by side.

**Files** — choose any file (image, PDF, archive, binary — the format does not
matter), choose where to save, enter the key, press *Encrypt*. The original
file name is recorded in the container and restored on decryption. *Inspect
header* shows the container's metadata without needing the key.

**Hash** — MD5, SHA-1, SHA-2, SHA-3 and BLAKE2 digests of text or a file, an
optional HMAC key, a *Compare with* box for checking a download, and a
password-storage demo that hashes a password with PBKDF2 and then verifies it.

Keyboard: `Ctrl+1/2/3` switch tabs, `Ctrl+Q` quits, `F1` explains the key
derivation.

---

## 3. How each requirement is met

| Requirement | Where | How |
|---|---|---|
| Encrypt text into encrypted text | `ui/text_tab.py` | UTF-8 → container → base64 |
| Encrypt files of any format | `ui/file_tab.py` | raw bytes, so images/PDFs/binaries all work |
| Decrypt with the right key *k* | `cipherkeep/ciphers.py` | every engine verifies a tag before returning plaintext |
| No other application can decrypt it | `cipherkeep/container.py` | private `.ck` layout, header authenticated as associated data |
| A hashing mechanism, separate | `cipherkeep/hashing.py` | 10 digest algorithms, HMAC, salted PBKDF2 password storage |
| Implement a cryptographic algorithm | `cipherkeep/ciphers.py` | SHA-256-counter stream cipher + columnar transposition, written from scratch |

---

## 4. How it works

### 4.1 From key to keys

```
key (k)  ──►  scrypt / PBKDF2  ──►  64 bytes  ──┬──►  32 bytes: encryption key
                + random salt                   └──►  32 bytes: MAC key
```

A password is never used as a key directly. It goes through a deliberately slow
key-derivation function together with a **fresh random salt for every file**,
so the same key produces a completely different ciphertext each time, and
guessing passwords costs the attacker real CPU time.

`scrypt` (default) is memory-hard: at `n=2**15, r=8` one derivation takes about
80 ms and touches 32 MiB — imperceptible for the user, ruinous for a
brute-force search. PBKDF2-HMAC-SHA256/SHA-512 are offered for comparison.

The 64 bytes are split into two keys on purpose: **using one key for both
confidentiality and integrity is a classic mistake**, so the encryption key and
the MAC key are always independent.

### 4.2 The three ciphers

| Name | What it is | When to use |
|---|---|---|
| `aes-256-gcm` | Industry standard, authenticated | **Real data.** The default. |
| `custom-sha256-ctr` | SHA-256 in counter mode, then a columnar transposition | Shows the custom algorithm; educational |
| `hybrid` | The custom cipher first, then AES-256-GCM over the result | Two independent layers |

The custom cipher is built from scratch:

```
keystream[i] = SHA256(key ‖ nonce ‖ counter)
ciphertext   = transpose( plaintext ⊕ keystream , column order from key )
```

The column order is a permutation derived from the key, so only a holder of the
key can undo the shuffle. Integrity comes from a separate HMAC-SHA256 tag.

Being honest about it: **the custom cipher alone is weaker than AES** — it is
there because the brief allows a custom algorithm, and because building one
demonstrates how the pieces fit together. Use `aes-256-gcm` for anything real.

### 4.3 The `.ck` container

```
┌───────────┬───────────┬──────────────────┬──────────────────┐
│  "CIPK"   │ header len│  header (JSON)   │   ciphertext     │
│  4 bytes  │  4 bytes  │    variable      │     variable     │
└───────────┴───────────┴──────────────────┴──────────────────┘
```

The header records the cipher, the KDF and its cost parameters, the salt, the
nonce, the original file name and size, and the creation time.

**The header is handed to the cipher as associated data.** That is what makes
the format self-verifying. Associated data is authenticated but not encrypted,
so if an attacker changes *any* header byte — the algorithm name, the salt, the
stored file name — decryption fails loudly instead of silently returning
garbage. It is also why a generic tool cannot forge a valid file even if it
works out the layout.

The trade-off: the header is readable without the key (which is what makes the
*Inspect header* button possible), so the **file name is not secret**. The file
*contents* are.

### 4.4 Why a wrong key is indistinguishable from a damaged file

Both raise the same `WrongKeyError`. Telling them apart would hand an attacker
a useful signal — a way to confirm a guessed key produced a "valid but
corrupt" result rather than a wrong one. Every comparison is also done with
`hmac.compare_digest`, so failures do not leak timing information.

---

## 5. Project layout

```
main.py                    entry point
run.bat                    double-click launcher

cipherkeep/               the engine — no GUI code at all
    kdf.py                 password -> key material (scrypt, PBKDF2)
    ciphers.py             AES-256-GCM, the custom cipher, the hybrid
    container.py           the .ck format, encrypt/decrypt for bytes and files
    hashing.py             digests, HMAC, password storage
    errors.py              the exception hierarchy

ui/                        the interface — no crypto code at all
    theme.py               colours, fonts, ttk styles
    widgets.py             shared widgets, work-area helper
    labels.py              display names for the algorithms
    dpi.py                 high-DPI awareness, so text is not stretched
    text_tab.py            Text tab
    file_tab.py            Files tab
    hash_tab.py            Hash tab
    app.py                 the window

tests/
    test_core.py           20 unit tests for the engine
    smoke_gui.py           22 tests that drive the real window

docs/
    make_figures.py        captures the three interface screenshots
    make_report.py         builds the PDF report with reportlab
    make_testing_plan.py   builds the CSE-453 software testing plan
    figures/               the captured screenshots, as PNG
```

The two PDFs those scripts produce — `CipherKeep-Project-Report.pdf` (15 pages)
and `CipherKeep-Software-Testing-Plan-<name>-<id>.pdf` (26 pages) — are generated
locally and are deliberately not committed to the repository.

The split matters: the engine can be tested without opening a window, and the
interface never touches a key directly.

---

## 6. The written report

`CipherKeep-Project-Report.pdf` is generated from `docs/make_report.py`, not
written by hand. It covers the requirements mapping, the system and
cryptographic design, a security analysis with the threat model, the full test
results, the defects found during development, and a statement of the
project's limitations.

The title page has blank lines for the student's name, ID, course and
institution — fill those in by hand, or add them to the `details` table in
`make_report.py` and rebuild.

## 7. Testing

`python -m unittest discover -v` runs 20 tests:

- a round trip for **every** cipher over 6 input shapes (empty, 1 byte,
  multi-byte UTF-8, 4096 bytes, all 256 byte values)
- every KDF
- a wrong key is rejected — for every cipher
- flipping **one bit** of the ciphertext is detected — for every cipher
- editing the header is detected
- garbage and truncated input are rejected, not crashed on
- a 200 kB binary file round-trips byte-identically
- a failed decryption writes **no** output file
- known-answer tests: SHA-256/MD5/SHA-1 of `"abc"`, HMAC-SHA256 from RFC 4231
- password records round-trip, are salted uniquely, and reject malformed input

`python tests\smoke_gui.py` builds the real window and drives the real buttons:
it encrypts and decrypts through the Text tab, round-trips a file through the
Files tab, checks a known SHA-256 vector through the Hash tab, and then walks
the entire widget tree to prove that no widget is clipped off the edge of its
container — the failure mode that a screenshot cannot diagnose. It also asserts
that the process is DPI aware and that Tk's reported screen size matches the
real display mode, which is what catches the window being silently stretched.

---

## 8. Limitations, honestly

- **No memory hardening.** The key lives in ordinary Python strings and bytes.
  A determined attacker with a memory dump could recover it. Python cannot do
  much better; a real product would keep keys in a locked memory region.
- **Files are read whole.** Encrypting reads the entire file into memory, so
  very large files need correspondingly large RAM. (Hashing does stream, in
  1 MiB blocks.)
- **No key stretching on user choice.** Cost parameters are fixed defaults;
  they are stored in each file's header, so raising them later does not break
  existing containers.
- **The custom cipher is not production-grade.** It is included to satisfy the
  brief, not to protect anything.
- **The header is not secret.** Original file names are visible to anyone with
  the container. Only the contents are protected.
- **No authenticated key exchange.** Both sides must already share the key *k*.
  There is no way to send it safely, and no public-key mode.
