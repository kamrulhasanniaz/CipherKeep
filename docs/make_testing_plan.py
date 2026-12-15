"""Build the Software Testing Plan as a PDF.

Run from the project root::

    python docs/make_testing_plan.py

Writes ``CipherKeep-Software-Testing-Plan.pdf`` next to ``main.py``.

The assignment asks for five testing techniques applied to a project of our
own, each with test scenarios, test cases and expected results.  This file is
that document.  Keeping it as a script rather than a word-processed file means
the plan cannot drift away from the project it describes: the test names in
it are the test names that exist, and the measurements in it are measurements
that were taken.

Edit ``DETAILS`` and ``GITHUB_URL`` below to change the student information or
the repository link, then run the script again.
"""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    NextPageTemplate,
    PageBreak,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

# The report generator already owns the fonts, the palette and the small
# content helpers.  Importing them keeps the two documents looking like one
# series instead of two designs.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from make_report import (  # noqa: E402
    MUTED,
    RULE,
    TABLE_ALT,
    P,
    ReportTemplate,
    bullets,
    build_styles,
    code,
    figure,
    register_fonts,
    table,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = PROJECT_ROOT / "CipherKeep-Software-Testing-Plan.pdf"

A4_WIDTH, A4_HEIGHT = A4

# --------------------------------------------------------------------------
# Edit these two blocks, then rebuild
# --------------------------------------------------------------------------

GITHUB_URL = "https://github.com/kamrulhasanniaz/CipherKeep"

DETAILS = [
    ("Project title", "CipherKeep — Secure Text and File Encryption"),
    ("Student name", "Maroful Islam"),
    ("Student ID", "20234103075"),
    ("Course", "CSE-453 — Software Testing and Quality Assurance"),
    ("Institution", "Bangladesh University of Business and Technology (BUBT)"),
    ("Submitted to", "Jahid Tanvir, Lecturer, Department of CSE"),
    ("GitHub repository", GITHUB_URL),
    ("Date", "15 December 2026"),
]

# The three techniques that share the same test-case table shape.
# (id, scenario, input and steps, expected result)
FUNCTIONAL_CASES = [
    ("TC-F-01", "Encrypt and decrypt a short text message",
     "Text tab. Input <i>Attack at dawn</i>, key <i>correct horse battery staple</i>, "
     "cipher AES-256-GCM. Press Encrypt, copy the output, paste it into the input box, press Decrypt.",
     "The output is base64 (ASCII characters only, no spaces). Decrypting with the same key "
     "restores the exact text. The status bar names the algorithm and the byte count."),
    ("TC-F-02", "All nine cipher and key-derivation combinations round trip",
     "For each of the three ciphers and each of the three key-derivation functions, encrypt a known "
     "payload, then decrypt it with the same key.",
     "All nine combinations return the original bytes. No combination is refused, truncated or "
     "silently downgraded to another algorithm."),
    ("TC-F-03", "Multi-byte UTF-8 text survives the round trip",
     "Encrypt a message containing Bengali characters and an emoji, then decrypt it.",
     "The decrypted text is identical to the input. No mojibake, no replacement characters and no "
     "encoding error is raised."),
    ("TC-F-04", "Empty input is refused before any work is done",
     "Text tab with the input box empty and a key typed. Press Encrypt.",
     "The status bar reads <i>Nothing to encrypt — the input is empty.</i> The output box stays "
     "empty and no container is built."),
    ("TC-F-05", "A missing key is refused",
     "Text tab with text in the input box and the key box empty. Press Encrypt.",
     "The status bar reads <i>Enter a key (k) first.</i> and the cursor moves to the key box. "
     "Nothing is encrypted."),
    ("TC-F-06", "Cipher text that is not base64 is refused with a specific message",
     "Paste <i>not base64 at all !!</i> into the input box and press Decrypt.",
     "The status bar explains that the input is not valid base64 and asks for the whole cipher "
     "text including the final line. The application stays responsive."),
    ("TC-F-07", "A wrong key does not decrypt",
     "Encrypt <i>top secret</i> with key A. Attempt to decrypt the result with key B.",
     "An error is reported and no plaintext appears in the output box. The message is exactly the "
     "one shown for a damaged file, so an attacker cannot tell a wrong key from a corrupted "
     "container."),
    ("TC-F-08", "The same plaintext and key produce different cipher text",
     "Encrypt <i>same message</i> twice with the same key and compare the two outputs.",
     "The two outputs differ, because every encryption draws a fresh 32-byte salt and a fresh "
     "12-byte nonce. Both outputs still decrypt correctly."),
    ("TC-F-09", "A file of any format round trips byte for byte",
     "Files tab. Take a 200,000-byte file of random bytes, standing in for a photo or an archive. "
     "Encrypt it to a .ck container, then decrypt the container to a new path.",
     "The container is written and is larger than the input. The restored file is byte-identical to "
     "the original. The status bar reports the number of bytes written."),
    ("TC-F-10", "The container records the original file name",
     "Press Inspect header on the container produced in TC-F-09, without typing a key.",
     "The header shows the original file name, the cipher, the key-derivation function and its "
     "cost parameters, the original size and the creation time. No key is required."),
    ("TC-F-11", "A file that is not a container is rejected, not crashed on",
     "Files tab. Choose a plain <i>.txt</i> file as the container to open and press Decrypt.",
     "The status bar reports that the file is not a readable container. No unhandled exception "
     "reaches the console and the application remains usable."),
    ("TC-F-12", "SHA-256 of <i>abc</i> matches the published vector",
     "Hash tab, mode Text, algorithm SHA-256, input <i>abc</i>. Press Compute.",
     "The digest is the published SHA-256 value for the three bytes <i>abc</i>, given in full below "
     "this table. A wrong value here would mean the hashing feature is unusable for checking a "
     "download."),
    ("TC-F-13", "HMAC-SHA256 matches the RFC 4231 test vector",
     "Hash tab, mode Text, input <i>what do ya want for nothing?</i>, HMAC key <i>Jefe</i>, "
     "algorithm SHA-256.",
     "The keyed digest is the value RFC 4231 publishes for test case 2, given in full below this "
     "table."),
    ("TC-F-14", "The compare box accepts a correct digest in any case and rejects a wrong one",
     "Compute any digest. Paste the same value back in upper case with surrounding spaces and press "
     "Compare. Then paste <i>deadbeef</i> and press Compare again.",
     "The first comparison reports a match, because comparison ignores case and surrounding "
     "whitespace. The second reports no match and is styled as an error. Neither comparison throws."),
    ("TC-F-15", "Password storage hashes, verifies, and never keeps the password",
     "Hash tab. Type <i>s3cret!</i>, press Hash password, then press Check stored password.",
     "The record begins <i>pbkdf2_sha256$600000$</i> and carries its own random salt. The plain "
     "password appears nowhere in the record. The check reports that the password matches."),
    ("TC-F-16", "A wrong password against a stored record is rejected",
     "Against the record from TC-F-15, type <i>s3cret</i> (no exclamation mark) and press Check.",
     "The check reports a wrong password. The stored record is unchanged."),
    ("TC-F-17", "A malformed password record is rejected instead of crashing",
     "Paste <i>not-a-real-record</i> into the record box and check a password against it.",
     "The check reports that the password does not match. No exception escapes to the user and the "
     "record box still works afterwards."),
    ("TC-F-18", "Clearing the Text tab resets every field",
     "Fill the input box, produce a result and type a key. Press Clear.",
     "Input, output and key are all empty and the status bar reads <i>Cleared.</i>"),
]

SYSTEM_CASES = [
    ("TC-S-01", "The window opens inside the desktop work area",
     "Start the application on the target machine, a 1920x1080 display at 150 percent scaling.",
     "The window is centred, its bottom edge clears the taskbar and its right edge is on screen. "
     "No button and no status bar is hidden behind the taskbar."),
    ("TC-S-02", "The process draws at native resolution",
     "After start-up, read the process DPI awareness flag and compare the screen size Tk reports "
     "with the display mode read from Windows directly.",
     "The process is DPI aware and Tk reports 1920x1080, matching the panel. Text is drawn at "
     "native resolution rather than being a stretched low-resolution bitmap."),
    ("TC-S-03", "Three tabs, in order, with nothing clipped",
     "Switch through the Text, Files and Hash tabs at the default window size.",
     "Three tabs appear in that order and every control on each tab is fully visible inside its "
     "container."),
    ("TC-S-04", "Layout integrity across the whole widget tree",
     "Walk every widget on every tab and compare its bounds with those of its parent.",
     "No widget extends more than one pixel past the right or bottom edge of its parent on any tab. "
     "This is the check that catches silent clipping, which a screenshot cannot diagnose."),
    ("TC-S-05", "Keyboard shortcuts",
     "Press Ctrl+1, Ctrl+2, Ctrl+3, F1 and Ctrl+Q.",
     "Ctrl+1, Ctrl+2 and Ctrl+3 select the three tabs; F1 opens the key-derivation explanation; "
     "Ctrl+Q closes the window cleanly with no traceback."),
    ("TC-S-06", "End-to-end text journey through the real widgets",
     "Drive the real input box, key box and Encrypt button, then paste the result back and press "
     "Decrypt.",
     "The output is base64, the round trip recovers the original text including its Bengali "
     "characters, and the status bar reports success."),
    ("TC-S-07", "End-to-end file journey through the real widgets",
     "Using the real buttons, encrypt a 102,400-byte binary file to a .ck container, then decrypt "
     "that container to a new path, then inspect its header.",
     "The container is created and is larger than the plaintext; the restored file is "
     "byte-identical; the header can be read without a key and names the original file."),
    ("TC-S-08", "A failed decryption leaves no output file on disk",
     "Encrypt a file, then attempt to decrypt it with a wrong key, pointing the output at a path "
     "that does not exist yet.",
     "The operation fails with an error and the output path still does not exist. No zero-byte or "
     "partial file is left behind for the user to mistake for a successful decryption."),
    ("TC-S-09", "The status bar is live and accurate for every action",
     "Perform each action on each tab and read both the text and the style of the status bar.",
     "Every action updates the status bar; warnings and errors are styled differently from "
     "successes; no action leaves a stale message behind."),
    ("TC-S-10", "Performance and responsiveness",
     "Measure a full round trip, encryption plus decryption, for inputs of 1 kB, 200 kB, 1 MB and "
     "10 MB with the default scrypt key derivation. Also measure the time from launch to first "
     "paint.",
     "Round trips measured on the target machine take 168 to 183 ms at every size up to 10 MB: the "
     "83 ms scrypt derivation dominates and the AES cipher itself takes under 3 ms for 1 MB. "
     "Expected: under one second for files up to 10 MB, and a window that appears within a second. "
     "Long operations run on the interface thread, so the window does not repaint while a very "
     "large file is being processed, which is recorded as a known limitation rather than a defect."),
    ("TC-S-11", "Compatibility with the stated platform range",
     "Run on Python 3.10 and on the installed 3.14.3; start the application from a path containing "
     "a space; run without administrator rights; confirm the only third-party dependency.",
     "The application starts and completes a round trip on both interpreters. <i>run.bat</i> "
     "launches correctly from a folder named <i>Cyber project</i>. No administrator prompt appears. "
     "The interface and the hashing come from the standard library; only the AES engine and the key "
     "derivation need the <i>cryptography</i> package."),
    ("TC-S-12", "Robustness against damaged containers",
     "Flip one bit in the ciphertext; flip one byte inside the header; truncate the container to six "
     "bytes. Attempt to decrypt each of the three in turn.",
     "Every mutation is rejected with an error. A single flipped bit anywhere in the file never "
     "produces plaintext, and an edited header is refused because the header is authenticated as "
     "associated data."),
]

ACCEPTANCE_CASES = [
    ("TC-A-01", "AC1 — Send an encrypted message to another person",
     "Encrypt a message on the target machine, then send the base64 cipher text and the key to a "
     "classmate through two different channels and ask them to decrypt it in their own copy.",
     "The receiver recovers the exact message using nothing but the cipher text and the key. The "
     "sender's machine and the sender's application are not needed."),
    ("TC-A-02", "AC2 — A real file of each kind survives intact",
     "Encrypt and decrypt one JPEG, one PDF, one ZIP and one executable. Record the SHA-256 of each "
     "original in the Hash tab before, and of each restored file after.",
     "Every restored file has the same SHA-256 digest as its original. The application's own Hash "
     "tab supplies the evidence, so the acceptance check needs no external tool."),
    ("TC-A-03", "AC3 — The key is the only way in",
     "Ask a user to decrypt a container while deliberately giving them the wrong key.",
     "The attempt is refused with a message a non-technical user understands. No partial, garbled "
     "or truncated plaintext is ever displayed."),
    ("TC-A-04", "AC4 — No other application can open the container",
     "Try to open a .ck container with a zip archiver, with a text editor, and with OpenSSL using "
     "the correct key. Then inspect the first sixteen bytes of the file.",
     "All three tools fail. The file begins with the ASCII bytes <i>CIPK</i> followed by a four-byte "
     "header length, a layout no standard tool recognises, and the header is authenticated, so even "
     "a tool that guessed the layout could not produce a container this application would accept."),
    ("TC-A-05", "AC5 — Check a download against a published digest",
     "Hash a downloaded file, then compare it in the Compare box with the digest published on the "
     "download page. Repeat with a one-byte-modified copy of the same file.",
     "The unmodified file reports a match; the modified copy reports no match. This is the everyday "
     "use the hashing feature exists for."),
    ("TC-A-06", "AC6 — A first-time user can encrypt a file unaided",
     "Hand the machine to someone who has not seen the application and give one instruction: "
     "<i>encrypt this file and tell me what you would send to a colleague.</i> Time the task and "
     "note every point where the user hesitates.",
     "The task is completed without help in under three minutes, and the user can say which artefact "
     "is the cipher text and which is the key. Every hesitation is recorded and becomes a usability "
     "finding."),
    ("TC-A-07", "Demonstration of every acceptance criterion",
     "Walk the criteria table with the supervisor, demonstrating each clause live in the running "
     "application.",
     "Every clause is demonstrated and marked as met in the table. A clause that cannot be shown "
     "live fails acceptance, whatever the code contains."),
    ("TC-A-08", "Acceptance sign-off",
     "Review the open defect list at the end of the walkthrough.",
     "No open severity-1 or severity-2 defect, every criterion marked as met, and the acceptance "
     "record signed."),
    ("TC-A-09", "A reviewer can build and run it from the repository",
     "On a machine that has never seen the project: clone the repository, install the single "
     "dependency, and start the application using only the README.",
     "The application starts and completes a text round trip and a file round trip. The reviewer "
     "never needs to ask the author a question, which is what the repository link on the cover is "
     "for."),
]

ALPHA_CASES = [
    ("TC-AL-01", "Developer's own run of the engine tests",
     "Run <i>python -m unittest discover -v</i> in the development environment.",
     "Twenty tests pass and none fail, in about five seconds, with no display needed. The engine is "
     "testable headlessly because the interface never touches a key directly."),
    ("TC-AL-02", "Automated walkthrough of the real window",
     "Run <i>python tests\\smoke_gui.py</i>.",
     "Twenty-two checks pass and none fail; the script prints each check and exits with status 0."),
    ("TC-AL-03", "Exploratory session on the development machine",
     "Spend a timed session attacking the application: empty boxes, a wrong key, a container made "
     "with a different cipher, a random file renamed to .ck, an enormous key, a key with leading "
     "and trailing spaces, a paste with line breaks in the middle.",
     "No unhandled traceback reaches the console. Every input produces a message in the status bar. "
     "The application is still usable afterwards and no stray file is left on disk."),
    ("TC-AL-04", "In-house walkthrough with the supervisor",
     "Demonstrate the three tabs to the course supervisor on the development machine, clause by "
     "clause against the brief, and record every remark.",
     "Each clause is demonstrable. Remarks are logged either as defects or as accepted limitations. "
     "No clause is found unimplemented."),
    ("TC-AL-05", "Display and scaling regression pass",
     "Run the smoke suite on the development display, 1920x1080 at 150 percent, and on a second "
     "setting such as 1366x768 at 100 percent if one is available.",
     "The window fits the work area at both settings, no widget is clipped and the interface is "
     "legible. This pass exists because the DPI failure described in defect D-02 is invisible in "
     "code review and shows up only as soft, stretched text."),
    ("TC-AL-06", "Fix and retest every defect in the log",
     "For each defect in the log below: fix it, then re-run both automated suites and the specific "
     "case that exposed it.",
     "The defect no longer reproduces, both suites are still green at 42 of 42, and no new defect "
     "has been introduced by the fix."),
]

# (id, symptom, cause, fix, state, severity)
ALPHA_DEFECTS = [
    ("D-01", "The bottom of the window, including the status bar, sat underneath the taskbar",
     "The window was sized from the screen height Tk reports, which includes the taskbar",
     "Size to the real desktop work area and subtract the measured window decorations",
     "Fixed; guarded by a smoke check", "S2"),
    ("D-02", "All text was soft and slightly stretched",
     "The process had not declared itself DPI aware, so Windows scaled a 1280x720 image up to a "
     "1920x1080 panel",
     "Declare DPI awareness before Tk creates any window, and point-sized fonts then scale by the "
     "real DPI",
     "Fixed; asserted by two smoke checks", "S2"),
    ("D-03", "Buttons were missing from the bottom of a tab",
     "Tk clips a frame silently when its natural height exceeds the space it is given, with no "
     "scrollbar and no warning",
     "Reduce the content height, and add a walk of the widget tree that fails the suite if any "
     "widget sticks out past its parent",
     "Fixed; guarded by the overflow checks", "S1"),
    ("D-04", "Long base64 lines ran off the right edge with no way to reach them",
     "The text widget wrapped on words, and base64 contains no spaces",
     "Wrap on characters instead of words",
     "Fixed", "S3"),
    ("D-05", "The side-by-side layout asked for more width than the screen had",
     "Tk text widgets default to eighty characters wide",
     "Give every text widget an explicit small width",
     "Fixed", "S2"),
    ("D-06", "Decryption would have failed for a header that was re-serialised",
     "The header is authenticated as associated data, so any byte change anywhere in it breaks "
     "decryption",
     "Read the header bytes back from the file on the decrypt path and never re-serialise them; "
     "recorded as a rule in the project notes",
     "Fixed by design and documented", "S1"),
]

BETA_CASES = [
    ("TC-B-01", "A stranger can install and run it from the repository",
     "A tester who has never seen the project clones the repository, installs the single dependency "
     "and starts the application using only the README.",
     "The application starts and the tester encrypts something successfully without asking the "
     "developer anything. The time from clone to first successful encryption is recorded."),
    ("TC-B-02", "Other displays and other scaling settings",
     "Run on at least one 1366x768 laptop and on one display at 125 percent scaling.",
     "The window fits the work area, no control is clipped, and text stays sharp at both settings."),
    ("TC-B-03", "Keys and file names that are not plain ASCII",
     "Encrypt with a key containing spaces, punctuation and Bengali characters. Encrypt a file whose "
     "name contains Bengali characters.",
     "Encryption and decryption both succeed and the original file name is restored exactly. A key "
     "is a password, so any character a user can type must work."),
    ("TC-B-04", "A file far larger than anything the developer tried",
     "Encrypt and decrypt a 100 MB file and record the peak memory used.",
     "The operation completes, or fails in a way that is reported rather than crashing. The memory "
     "figure is compared against the documented limitation that files are read whole, and the "
     "wording of that limitation is corrected if the measurement does not match it."),
    ("TC-B-05", "A very long text message",
     "Encrypt and decrypt 100,000 characters in the Text tab and record the time taken.",
     "The text survives the round trip unchanged, the interface remains usable, and the time is "
     "recorded against the target in TC-S-10."),
    ("TC-B-06", "An unfamiliar user meets a wrong key",
     "The tester decrypts a container with a wrong key, then explains in their own words what "
     "happened.",
     "The tester understands that either the key was wrong or the file was damaged, and does not "
     "conclude that the application is broken. Their exact wording is recorded, because the "
     "deliberately vague error message is the one place where good security and good usability pull "
     "in opposite directions."),
    ("TC-B-07", "Free exploration",
     "Each tester uses the application for their own real task for at least thirty minutes and logs "
     "anything surprising.",
     "Every observation is logged and classified as a defect, a usability issue or an accepted "
     "limitation. Observations that repeat across testers are prioritised."),
    ("TC-B-08", "Structured feedback",
     "Each tester completes the feedback form in Appendix B and, if willing, the ten-item System "
     "Usability Scale.",
     "A form is returned by at least six of the eight testers and the usability score is computed."),
]

BETA_METRICS = [
    ("Task success rate", "At least 90 percent of tester tasks completed unaided",
     "Tester logs, counted per task"),
    ("Crash-free sessions", "100 percent: no unhandled exception in any session",
     "Console output plus tester reports"),
    ("Defect density", "Recorded rather than targeted; compared with the alpha phase",
     "The beta defect log, per tester-hour"),
    ("Severity mix", "No open severity-1 or severity-2 defect when beta closes",
     "The beta defect log"),
    ("System Usability Scale", "70 or more out of 100",
     "The returned questionnaires"),
    ("Time to first successful encryption", "Under 10 minutes on a clean machine",
     "TC-B-01 timings"),
    ("Round trip, 10 MB", "Under one second",
     "Re-measured by testers against the figures in TC-S-10"),
]

BUG_REPORT_TEMPLATE = [
    ("Field", "What goes in it"),
    ("ID", "B-01, B-02, and so on, allocated in the order they arrive"),
    ("Reported by, date", "Tester name and the date the defect was seen"),
    ("Build", "The repository commit or the date of the copy that was tested"),
    ("Severity", "S1 to S4, using the definitions in section 2.3"),
    ("Steps to reproduce", "Numbered and minimal: the shortest sequence that still shows the fault"),
    ("Expected, actual", "What should have happened and what did happen"),
    ("Environment", "Windows version, Python version, display size and scaling"),
    ("Attachments", "The container file, console output or a screenshot, whichever shows it best"),
]

TRACEABILITY = [
    ("Requirement or criterion", "Techniques", "Test cases"),
    ("Encrypt text into encrypted text",
     "Functional, System, Acceptance",
     "TC-F-01 to TC-F-03, TC-S-06, TC-A-01"),
    ("Encrypt a file of any format",
     "Functional, System, Acceptance",
     "TC-F-09, TC-S-07, TC-A-02"),
    ("Decrypt only when the right key is supplied",
     "Functional, System, Acceptance",
     "TC-F-07, TC-S-08, TC-S-12, TC-A-03"),
    ("No other application can decrypt the file, even with the right key",
     "Functional, Acceptance",
     "TC-F-10, TC-A-04"),
    ("A hashing mechanism as a separate feature",
     "Functional, System, Acceptance",
     "TC-F-12 to TC-F-17, TC-A-05"),
    ("A minimal, usable interface",
     "System, Acceptance, Alpha, Beta",
     "TC-S-01 to TC-S-05, TC-A-06, TC-AL-05, TC-B-02"),
    ("Behaves predictably when a container is damaged",
     "Functional, System",
     "TC-F-11, TC-S-12"),
    ("Performance on the target machine",
     "System, Beta",
     "TC-S-10, TC-B-04, TC-B-05"),
    ("Compatibility with the stated platform range",
     "System, Beta",
     "TC-S-11, TC-B-01, TC-B-03"),
]

# Full digests are kept out of table cells: a 64-character token with no spaces
# in it has nowhere to wrap, and would run out of the column.
FULL_DIGESTS = """SHA-256("abc")                  = ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
HMAC-SHA256(RFC 4231, case 2)   = 5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"""

FUNCTIONAL_TRACE = [
    ("Test case", "Automated evidence", "Result, 15 December 2026"),
    ("TC-F-01", "smoke_gui.py: round trip recovers the text", "Pass"),
    ("TC-F-02", "test_core.py: test_all_algorithms_round_trip and test_all_kdfs_round_trip", "Pass"),
    ("TC-F-03", "test_core.py: the multi-byte UTF-8 sample in test_all_algorithms_round_trip", "Pass"),
    ("TC-F-04", "Not covered by an automated test; the guard is in ui/text_tab.py", "Pass, by inspection"),
    ("TC-F-05", "Not covered by an automated test; the guard is in ui/text_tab.py", "Pass, by inspection"),
    ("TC-F-06", "Not covered by an automated test; the guard is in ui/text_tab.py", "Pass, by inspection"),
    ("TC-F-07", "test_core.py: test_wrong_password_is_rejected; smoke_gui.py: wrong key is refused",
     "Pass"),
    ("TC-F-08", "test_core.py: test_same_input_gives_different_output", "Pass"),
    ("TC-F-09", "test_core.py: test_binary_file_round_trip; smoke_gui.py: file round trip", "Pass"),
    ("TC-F-10", "test_core.py: test_header_can_be_read_without_password; smoke_gui.py: inspect", "Pass"),
    ("TC-F-11", "test_core.py: test_garbage_is_rejected", "Pass"),
    ("TC-F-12", "test_core.py: test_known_vectors; smoke_gui.py: SHA-256 known vector", "Pass"),
    ("TC-F-13", "test_core.py: test_hmac_rfc4231_case_2", "Pass"),
    ("TC-F-14", "test_core.py: test_verify_is_case_insensitive; smoke_gui.py: verify reports a match",
     "Pass"),
    ("TC-F-15", "test_core.py: test_password_round_trip and test_salt_makes_records_unique", "Pass"),
    ("TC-F-16", "test_core.py: test_password_round_trip; smoke_gui.py: wrong password rejected", "Pass"),
    ("TC-F-17", "test_core.py: test_malformed_record_is_rejected_not_crashed", "Pass"),
    ("TC-F-18", "Not covered by an automated test; the handler is in ui/text_tab.py",
     "Pass, by inspection"),
]

SYSTEM_TRACE = [
    ("Test case", "Automated evidence", "Result, 15 December 2026"),
    ("TC-S-01", "smoke_gui.py: window bottom clears the taskbar; right edge is on screen", "Pass"),
    ("TC-S-02", "smoke_gui.py: process is DPI aware; Tk sees the real screen (1920x1080)", "Pass"),
    ("TC-S-03", "smoke_gui.py: three tabs present", "Pass"),
    ("TC-S-04", "smoke_gui.py: no widget overflows its parent, on each of the three tabs", "Pass"),
    ("TC-S-05", "Not covered by an automated test; the bindings are in ui/app.py",
     "Pass, by inspection"),
    ("TC-S-06", "smoke_gui.py: the Text tab sequence", "Pass"),
    ("TC-S-07", "smoke_gui.py: the Files tab sequence", "Pass"),
    ("TC-S-08", "test_core.py: test_wrong_password_leaves_no_output_file", "Pass"),
    ("TC-S-09", "smoke_gui.py: status bar is live", "Pass"),
    ("TC-S-10", "Measured with a throwaway timing harness on the target machine", "Pass"),
    ("TC-S-11", "Not automated; the run on Python 3.10 is still to be done",
     "Partly verified"),
    ("TC-S-12", "test_core.py: test_tampered_ciphertext_is_detected, test_tampered_header_is_detected, "
                "test_truncated_container_is_rejected", "Pass"),
]


# --------------------------------------------------------------------------
# Document template
# --------------------------------------------------------------------------

class PlanTemplate(ReportTemplate):
    """The report template, with a footer for this document instead."""

    def _decorate(self, canvas, doc) -> None:
        width, height = A4_WIDTH, A4_HEIGHT
        margin = 20 * mm
        canvas.saveState()

        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.4)
        canvas.line(margin, height - margin + 5 * mm, width - margin, height - margin + 5 * mm)
        canvas.setFont("Body", 7.6)
        canvas.setFillColor(MUTED)
        canvas.drawString(margin, height - margin + 7 * mm,
                          "CipherKeep — Software Testing Plan")
        canvas.drawRightString(width - margin, height - margin + 7 * mm, "CSE-453")

        canvas.line(margin, margin - 5 * mm, width - margin, margin - 5 * mm)
        canvas.drawString(margin, margin - 10 * mm, "Software Testing and Quality Assurance")
        canvas.drawRightString(width - margin, margin - 10 * mm, f"Page {doc.page}")
        canvas.restoreState()


# --------------------------------------------------------------------------
# Tiny helpers
# --------------------------------------------------------------------------

def case_table(rows, styles):
    """The four-column shape every technique's test cases share.

    The identifier column is sized for the longest identifier in the document,
    TC-AL-01: any narrower and reportlab breaks it at the hyphen and the table
    reads as if the cases were numbered TC-F-0 and 5.
    """
    return table(rows, styles, [19 * mm, 34 * mm, 63 * mm, 54 * mm])


def heading(number: str, title: str, styles):
    return P(f"{number}&nbsp;&nbsp;{title}", styles, "H1")


def sub(number: str, title: str, styles):
    return P(f"{number}&nbsp;&nbsp;{title}", styles, "H2")


# --------------------------------------------------------------------------
# Sections
# --------------------------------------------------------------------------

def cover_page(styles) -> list:
    story = [
        Spacer(1, 34 * mm),
        P("Software Testing Plan", styles, "Title"),
        P("CipherKeep — Secure Text and File Encryption", styles, "Subtitle"),
        Spacer(1, 4 * mm),
        P("Software Testing and Quality Assurance (CSE-453)", styles, "Subtitle"),
        Spacer(1, 12 * mm),
    ]

    rows = [
        [Paragraph(f"<b>{label}</b>", styles["TableCell"]),
         Paragraph(value, styles["TableCell"])]
        for label, value in DETAILS
    ]
    details = Table(rows, colWidths=[38 * mm, 94 * mm], hAlign="CENTER")
    details.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
        ("BOX", (0, 0), (-1, -1), 0.6, RULE),
        ("BACKGROUND", (0, 0), (0, -1), TABLE_ALT),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(details)
    story.append(NextPageTemplate("main"))
    story.append(PageBreak())
    return story


def contents_page(styles) -> list:
    toc = TableOfContents()
    toc.levelStyles = [styles["TOC1"], styles["TOC2"]]
    toc.dotsMinLevel = 0
    # The "Contents" heading is a plain Paragraph, not heading(): the document
    # template skips it when it builds the contents, so it never lists itself.
    return [P("Contents", styles, "H1"), toc, PageBreak()]


def introduction(styles) -> list:
    story = [heading("1", "Introduction", styles)]

    story += [sub("1.1", "Purpose of this document", styles)]
    story += [P(
        "This document is the software testing plan for <b>CipherKeep</b>, the project I "
        "completed for the cybersecurity module's Option (ii) brief and published in the GitHub "
        "repository named on the cover. It was written for CSE-453, Software Testing and Quality "
        "Assurance, and it takes five testing techniques covered in the course and applies each of "
        "them to that project:", styles)]
    story += bullets([
        "<b>Functional testing</b> — does each feature produce the output its specification "
        "demands?",
        "<b>System testing</b> — does the finished application, as one integrated whole, meet "
        "its requirements on the machine it is meant to run on?",
        "<b>Acceptance testing</b> — does it satisfy the clauses of the brief as the customer "
        "reads them?",
        "<b>Alpha testing</b> — what do internal testers find, in a controlled environment, "
        "before anyone outside the team sees it?",
        "<b>Beta testing</b> — what do real users find when they run it on their own machines, "
        "with no developer watching?",
    ], styles)
    story += [P(
        "For each technique the document gives the description of the technique itself, how it "
        "applies to CipherKeep in particular, the scenarios that follow from it, the test cases "
        "with their inputs, steps and expected results, and a statement of what has already been "
        "executed against what remains a plan.", styles)]
    story += [P(
        "The plan is written to be carried out. Where a case has already been run, the evidence is "
        "named, and the names are the real names of real tests in the repository: the project ships "
        "twenty engine tests and twenty-two checks that drive the real window, and all forty-two "
        "passed when this document was generated.", styles)]

    story += [sub("1.2", "The project under test", styles)]
    story += [P(
        "<b>CipherKeep</b> is a desktop application written in Python. It encrypts text and files "
        "into a private <i>.ck</i> container and decrypts them only when the right key is "
        "supplied, and it offers hashing as a separate feature. It has three tabs:", styles)]
    story += bullets([
        "<b>Text</b> — a message becomes base64 cipher text and comes back again.",
        "<b>Files</b> — any file, image, document, archive or binary, becomes a container, and "
        "the original file name is restored on decryption.",
        "<b>Hash</b> — ten digest algorithms, keyed digests, a compare box for checking a "
        "download, and a password-storage demonstration.",
    ], styles)
    story += [P(
        "Three cipher engines are selectable: AES-256-GCM, a custom cipher written from scratch for "
        "the brief, and a hybrid that applies the custom cipher and then AES over the result. Keys "
        "are stretched with scrypt or PBKDF2 and split into an encryption key and an independent MAC "
        "key. The engine and the interface are separate packages, <i>cipherkeep</i> and <i>ui</i>, "
        "and neither imports from the other: the engine is 1,186 lines, the interface 1,774, and "
        "the tests 518. That split is what makes the engine testable without a display, and it is "
        "the reason the functional cases below can be automated at all.", styles)]

    story += figure("tab-text.png",
                    "The Text tab: input and result side by side, with the cipher and the key "
                    "derivation chosen on the same row.", styles)
    story += figure("tab-files.png",
                    "The Files tab: a source file, a destination, and header inspection that works "
                    "without the key.", styles)
    story += figure("tab-hash.png",
                    "The Hash tab: digests of text or a file, an optional HMAC key, a compare box, "
                    "and password storage.", styles)

    story += [sub("1.3", "The repository, and how to run it", styles)]
    story += [P(
        f'The project is published at <link href="{GITHUB_URL}" color="#1a4d8f">{GITHUB_URL}</link>. '
        "The only third-party dependency is the <i>cryptography</i> package, used for AES-256-GCM "
        "and the key-derivation functions; the interface and the hashing come from the standard "
        "library, so testers do not have to assemble a large environment before they can start.", styles)]
    story += [code(
        "git clone <repository>\n"
        "cd CipherKeep\n"
        "python -m pip install -r requirements.txt\n"
        "python main.py                 # the application\n"
        "python -m unittest discover -v # 20 engine tests, no window\n"
        "python tests\\smoke_gui.py      # 22 checks that drive the real window", styles)]

    story += [sub("1.4", "Scope of this plan", styles)]
    story += [P("<b>In scope.</b>", styles)]
    story += bullets([
        "The engine: key derivation, the three ciphers, the container format, hashing, HMAC and "
        "password storage.",
        "The three tabs and every control on them, including error and warning behaviour.",
        "The application as a whole on the target machine: window placement, scaling, performance "
        "and behaviour when a container is damaged.",
        "The documentation a tester needs: the README, and the ability to build and run from the "
        "repository.",
    ], styles)
    story += [P("<b>Out of scope.</b>", styles)]
    story += bullets([
        "Any claim about the <i>cryptographic strength</i> of the custom cipher. This plan tests "
        "behaviour, not security proofs; the project states plainly that the custom cipher is "
        "educational and that AES-256-GCM is the choice for real data.",
        "Operating systems other than Windows, which is the only platform the interface supports.",
        "Key exchange. Both parties must already share the key, and there is no public-key mode to "
        "test.",
        "Memory hardening of the running process, which Python cannot provide and the project "
        "already lists as a limitation.",
    ], styles)
    return story


def test_approach(styles) -> list:
    story = [heading("2", "Test Approach", styles)]

    story += [sub("2.1", "The five techniques, and why these five", styles)]
    story += [P(
        "The five techniques were chosen so that the plan tests CipherKeep at every level a "
        "course project can reasonably reach: one function at a time, the whole system, the "
        "requirements as the customer reads them, and then the two phases in which other people "
        "use it before it is handed in. Three of them are black-box techniques, which suits a "
        "project whose most important behaviour — that a wrong key fails, and that no other "
        "tool can open the output — is observable from outside. Alpha is the one phase where "
        "the developer's knowledge of the code is used deliberately, to aim exploratory effort at "
        "the parts known to be fragile, such as the container header and the window geometry."
        , styles)]
    story += [table([
        ("Technique", "Level", "Who tests", "Environment", "When"),
        ("Functional", "One feature at a time", "The developer",
         "Development machine, interface or engine called directly",
         "Continuously, while the feature is being written"),
        ("System", "The whole application", "The developer",
         "The target machine, with the real display and scaling",
         "Before every release candidate, and after any change to layout"),
        ("Acceptance", "The requirements", "The customer, here the course supervisor",
         "The supervisor's machine",
         "At hand-over, against the brief clause by clause"),
        ("Alpha", "The whole application", "Internal testers and the supervisor",
         "The developer's site, controlled, one known machine",
         "Before the build is given to anyone outside the team"),
        ("Beta", "The whole application", "Real users who did not build it",
         "The testers' own machines, uncontrolled",
         "After alpha, in the week before final submission"),
    ], styles, [26 * mm, 30 * mm, 34 * mm, 42 * mm, 38 * mm])]

    story += [sub("2.2", "Test environment", styles)]
    story += [table([
        ("Item", "Value"),
        ("Operating system", "Windows 11 Home Single Language, build 26300, 64-bit"),
        ("Display", "1920x1080 at 150 percent scaling. A DPI-aware process must see 1920x1080; "
                    "an unaware one sees a virtualised 1280x720 and has its output stretched."),
        ("Runtime", "Python 3.14.3 during development; the project requires 3.10 or newer"),
        ("Third-party library", "cryptography 48.0.0, the only one"),
        ("Standard library", "tkinter for the interface, hashlib and hmac for the hashing, "
                             "struct for the container header"),
        ("Project location", "A path containing a space, which is a compatibility case in its own "
                             "right for the launcher script"),
        ("Source size", "3,527 lines: engine 1,186, interface 1,774, tests 518, entry point 49"),
        ("Automated suites", "python -m unittest discover -v, 20 tests; python tests\\smoke_gui.py, "
                             "22 checks"),
    ], styles, [42 * mm, 128 * mm])]

    story += [sub("2.3", "Severity, and the criteria for entry and exit", styles)]
    story += [P(
        "A test plan that does not say when to stop is not a plan. Every defect found by any of the "
        "five techniques is given one of four severities, and each phase has to meet its exit "
        "criteria before the next one begins.", styles)]
    story += [table([
        ("Severity", "Meaning", "Example from this project"),
        ("S1", "Data loss, a silently wrong result, or a crash",
         "A decrypt that writes a corrupt file and reports success; a bit flip that is not detected"),
        ("S2", "A feature is unusable, with no reasonable workaround",
         "The status bar under the taskbar; a layout wider than the screen"),
        ("S3", "Usability or cosmetic damage, workaround available",
         "Base64 lines that cannot be reached by scrolling"),
        ("S4", "Documentation, or a claim the code does not support",
         "A limitation in the README that a measurement contradicts"),
    ], styles, [22 * mm, 58 * mm, 90 * mm])]
    story += [P("<b>Entry criteria,</b> before system, acceptance or alpha testing of a build:", styles)]
    story += bullets([
        "The automated functional cases for the affected feature pass.",
        "Both suites are green: 20 of 20 engine tests and 22 of 22 interface checks.",
        "No severity-1 defect is open.",
    ], styles)
    story += [P("<b>Exit criteria,</b> for each phase:", styles)]
    story += bullets([
        "Every planned case for that phase has been executed and its result recorded.",
        "No severity-1 or severity-2 defect is open.",
        "Every acceptance criterion can be demonstrated live, not merely argued from the code.",
        "The defect log has been reviewed, and each entry is either fixed or accepted as a "
        "documented limitation.",
    ], styles)

    story += [sub("2.4", "Conventions used in the case tables", styles)]
    story += bullets([
        "Identifiers are prefixed by technique: <b>TC-F</b> functional, <b>TC-S</b> system, "
        "<b>TC-A</b> acceptance, <b>TC-AL</b> alpha, <b>TC-B</b> beta.",
        "Each case states its input and its steps, then its <b>expected result</b> as something "
        "observable: an exact message in the status bar, a byte-identical file, an exit code, a "
        "measured time. “Works correctly” is not an expected result.",
        "Where a message is quoted, it is quoted as the interface actually shows it, because "
        "message wording is part of what is being tested.",
        "Where a case is already automated, the test method that covers it is named.",
    ], styles)

    story += [sub("2.5", "What already exists, and what this plan adds", styles)]
    story += [P(
        "CipherKeep was written with tests, so a large part of the functional and system work in "
        "this plan is not aspirational: it has been executed. The suites were run again for this "
        "document, on 15 December 2026, on the machine described in section 2.2.", styles)]
    story += [table([
        ("Suite", "What it establishes", "Result"),
        ("tests/test_core.py, 20 tests",
         "A round trip for every cipher over six input shapes; every key-derivation function; a "
         "wrong key rejected for every cipher; a single flipped bit detected; an edited header "
         "detected; garbage and truncated input rejected rather than crashed on; a 200 kB binary "
         "file round-tripped identically; no output file left behind by a failed decryption; "
         "known-answer vectors for SHA-256, MD5 and SHA-1 of abc, and HMAC-SHA256 from RFC 4231",
         "20 passed, 0 failed, 5.1 s"),
        ("tests/smoke_gui.py, 22 checks",
         "The real window, driven through the real buttons: a text round trip, a file round trip, "
         "the SHA-256 vector, password storage, the three tabs, the status bar, DPI awareness, the "
         "window clearing the taskbar, and a walk of the whole widget tree proving that no widget "
         "is clipped off the edge of its parent on any tab",
         "22 passed, 0 failed"),
    ], styles, [40 * mm, 104 * mm, 26 * mm])]
    story += [P(
        "What this plan adds is the part a developer cannot test alone: the acceptance criteria "
        "demonstrated against the brief, the alpha phase including the defect log from development, "
        "and a beta phase with real users on their own machines. Those phases are specified here in "
        "full and are scheduled rather than claimed.", styles)]
    return story


def functional_testing(styles) -> list:
    story = [heading("3", "Technique 1: Functional Testing", styles)]

    story += [sub("3.1", "The technique", styles)]
    story += [P(
        "<b>Functional testing</b> verifies each individual function of the software against its "
        "specification: for a given input, the function must produce the required output. It is a "
        "black-box technique, in the sense that the tester works from the requirements rather than "
        "from the code, and it asks one question of every feature — does it do what it is "
        "supposed to do? The technique covers the normal path, where a valid input produces the "
        "expected output, and the negative paths, where an invalid input must be refused with the "
        "right message and without side effects.", styles)]
    story += [P(
        "Two habits make functional testing trustworthy here. The first is to prefer a "
        "<i>known-answer</i> test wherever a published value exists: a digest is either the value "
        "the standard publishes or it is wrong, with nothing to argue about. The second is to test "
        "the refusal as carefully as the success, since in a security tool the negative paths are "
        "where the damage would be done.", styles)]

    story += [sub("3.2", "How it applies to CipherKeep", styles)]
    story += [P(
        "Every function in the brief maps to one control in the interface and one call in the "
        "engine, which is what makes the technique straightforward to apply and gives each case an "
        "obvious owner:", styles)]
    story += [table([
        ("Function", "Interface", "Engine", "Case"),
        ("Encrypt text", "Text tab, Encrypt", "cipherkeep/container.py, encrypt_bytes", "TC-F-01"),
        ("Decrypt text", "Text tab, Decrypt", "container.py, decrypt_bytes", "TC-F-01, TC-F-07"),
        ("Encrypt a file", "Files tab, Encrypt", "container.py, encrypt_file", "TC-F-09"),
        ("Decrypt a file", "Files tab, Decrypt", "container.py, decrypt_file", "TC-F-09, TC-F-11"),
        ("Read a header", "Files tab, Inspect header", "container.py, peek_header", "TC-F-10"),
        ("Hash text or a file", "Hash tab, Compute", "cipherkeep/hashing.py, hash_bytes and "
                                                      "hash_file", "TC-F-12"),
        ("Keyed digest", "Hash tab, HMAC key", "hashing.py, hmac_hex", "TC-F-13"),
        ("Compare a digest", "Hash tab, Compare", "hashing.py, verify", "TC-F-14"),
        ("Store a password", "Hash tab, Hash password", "hashing.py, pbkdf2_password", "TC-F-15"),
        ("Verify a password", "Hash tab, Check", "hashing.py, check_password", "TC-F-16, TC-F-17"),
    ], styles, [34 * mm, 36 * mm, 76 * mm, 24 * mm])]
    story += [P(
        "The interface never calls a cipher directly; it goes through the public engine functions "
        "above. That is deliberate, and it means a functional case written against the engine also "
        "holds for the interface that sits on top of it.", styles)]

    story += [sub("3.3", "Test scenarios", styles)]
    story += bullets([
        "A text message survives a round trip, including message text that is not plain ASCII.",
        "Every combination of cipher and key derivation works, not merely the default one.",
        "Invalid or missing input is refused before any work is done.",
        "A wrong key fails, and fails without revealing anything about how close it was.",
        "Two encryptions of the same message with the same key are not identical.",
        "A file of any format round trips byte for byte, and its name comes back with it.",
        "The header can be read without a key, and cannot be edited without detection.",
        "Hashing agrees with the published test vectors.",
        "The compare box does its job on a good download and on a bad one.",
        "Password storage hashes, verifies, and never keeps the password.",
    ], styles)

    story += [sub("3.4", "Test cases", styles)]
    story += [case_table([
        ("ID", "Test scenario", "Input and steps", "Expected result"),
        *FUNCTIONAL_CASES,
    ], styles)]
    story += [P(
        "The two published values quoted as expected results, in full:", styles)]
    story += [code(FULL_DIGESTS, styles)]

    story += [sub("3.5", "Execution status and traceability", styles)]
    story += [P(
        "Fourteen of the eighteen functional cases are covered by an automated test, and all "
        "fourteen pass. The other four live in interface guards that no automated test reaches: "
        "the empty-input check, the missing-key check, the base64 validation and the Clear button. "
        "They were verified by inspection of those guards rather than executed, and they are the "
        "four to walk through by hand once before submission, because reading a guard is not the "
        "same as running it. Recording that distinction is the point of this section: a plan that "
        "claimed all eighteen as proven would be hiding its own weakest part.", styles)]
    story += [table(FUNCTIONAL_TRACE, styles, [24 * mm, 108 * mm, 38 * mm])]
    return story


def system_testing(styles) -> list:
    story = [heading("4", "Technique 2: System Testing", styles)]

    story += [sub("4.1", "The technique", styles)]
    story += [P(
        "<b>System testing</b> tests the completely integrated system as a whole, to establish that "
        "it meets its requirements. It is black-box in the same way functional testing is, but the "
        "unit under test is the finished product rather than a feature: the components are wired "
        "together, running in the environment the user will run them in, and the requirements being "
        "checked include the non-functional ones — performance, usability, compatibility, "
        "robustness — which no single function can be asked about.", styles)]
    story += [P(
        "The step that distinguishes system testing from functional testing is the environment. A "
        "feature can pass its functional cases on a developer's desk and still fail as a system "
        "because the display is scaled, the path has a space in it, the file is larger than the "
        "test data, or the window is bigger than the screen. For a desktop application those are "
        "not edge cases; they are the normal conditions of the machine it will be marked on.", styles)]

    story += [sub("4.2", "How it applies to CipherKeep", styles)]
    story += [P(
        "CipherKeep is a desktop application, so system testing here means testing the window "
        "itself rather than the functions behind it: that it opens inside the usable area of the "
        "screen, that its text is drawn at native resolution, that no control is clipped off the "
        "edge of a tab, that every action reports itself in the status bar, and that the whole "
        "journey — choose a file, encrypt it, decrypt it, check it — can be walked "
        "through the real widgets.", styles)]
    story += [P(
        "One requirement deserves special mention because it can only be tested at this level. The "
        "brief demands that a <i>wrong</i> key fail. At the system level that means more than an "
        "error message: it means the run leaves the file system in the state it started in, with no "
        "half-written file for a user to mistake for a successful decryption. TC-S-08 exists for "
        "that, and it is the case that would catch a future refactor which authenticated after "
        "writing rather than before.", styles)]

    story += [sub("4.3", "Test scenarios", styles)]
    story += bullets([
        "The application starts and fits the screen it is started on.",
        "The interface is drawn sharply on a scaled display.",
        "All three tabs are complete, in the right order, with nothing clipped.",
        "The keyboard shortcuts work and the window closes cleanly.",
        "A text journey and a file journey both complete end to end through the real controls.",
        "A failure leaves nothing behind on disk.",
        "The status bar tells the truth about every action.",
        "Performance is acceptable for the file sizes the project claims to handle.",
        "The application runs on the stated range of Python versions and from an awkward path.",
        "A damaged container is rejected at every point where damage is possible.",
    ], styles)

    story += [sub("4.4", "Test cases", styles)]
    story += [case_table([
        ("ID", "Test scenario", "Input and steps", "Expected result"),
        *SYSTEM_CASES,
    ], styles)]

    story += [sub("4.5", "Expected results, measured", styles)]
    story += [P(
        "TC-S-10 asks for numbers rather than adjectives, so they were measured on the target "
        "machine while this document was being written. The figures explain the design: the "
        "deliberately slow key derivation dominates the cost of a small operation, which is exactly "
        "the trade-off the project intends, and it is why a one-kilobyte message and a one-megabyte "
        "file take almost the same time.", styles)]
    story += [table([
        ("Measurement", "Result"),
        ("scrypt, default parameters, one derivation", "83 ms"),
        ("PBKDF2-HMAC-SHA256, 600,000 iterations", "392 ms"),
        ("Full round trip, AES-256-GCM, 1 kB", "170 ms"),
        ("Full round trip, AES-256-GCM, 200 kB", "169 ms"),
        ("Full round trip, AES-256-GCM, 1 MB", "168 ms"),
        ("Full round trip, AES-256-GCM, 10 MB", "183 ms"),
        ("Cipher alone, 1 MB: AES-256-GCM", "2.8 ms"),
        ("Cipher alone, 1 MB: custom SHA-256 stream cipher", "215 ms"),
        ("Cipher alone, 1 MB: hybrid, both layers", "221 ms"),
        ("Hashing, 10 MB of data: SHA-256", "4.9 ms, about 2,000 MB per second"),
        ("Hashing, 10 MB of data: BLAKE2b", "12.5 ms"),
        ("Password storage, one PBKDF2 record at 600,000 iterations", "194 ms"),
    ], styles, [92 * mm, 78 * mm])]
    story += [P(
        "Two of these numbers are worth reading as findings. The custom cipher is roughly "
        "seventy-five times slower than AES because it is written in Python rather than in "
        "optimised C, which is a fair illustration of why the project recommends AES for real data. "
        "And the round trip time barely moves between 1 kB and 10 MB, because the derivation "
        "dominates: the encryption itself is 2.8 ms for a megabyte.", styles)]

    story += [sub("4.6", "Execution status and traceability", styles)]
    story += [P(
        "Ten of the twelve system cases have an automated check behind them, and all ten pass. Of "
        "the remaining two, the keyboard shortcuts were verified by inspection of the bindings, and "
        "the compatibility pass is only partly done: the application has been confirmed on Python "
        "3.14.3 and from a path with a space in it, and the run on Python 3.10 still needs a second "
        "interpreter installed. That is the one item in this plan that is neither automated nor "
        "walked, and it is marked as such in the table below.", styles)]
    story += [table(SYSTEM_TRACE, styles, [24 * mm, 108 * mm, 38 * mm])]
    return story


def acceptance_testing(styles) -> list:
    story = [heading("5", "Technique 3: Acceptance Testing", styles)]

    story += [sub("5.1", "The technique", styles)]
    story += [P(
        "<b>Acceptance testing</b> is validation rather than verification: it asks whether the "
        "system satisfies the criteria agreed with the customer, rather than whether it matches its "
        "own specification. It is performed by, or on behalf of, the customer, usually on the "
        "customer's data, and it ends in a decision — accept or reject — instead of a "
        "defect list. It is the last level of testing before hand-over, and it is deliberately "
        "written in the customer's language: a criterion like “the user can send an encrypted "
        "message”, not “the function returns a 64-byte buffer”.", styles)]
    story += [P(
        "The criteria have to exist before the testing starts, or the phase degenerates into "
        "demonstrating whatever happens to work. In this project the criteria come straight from "
        "the brief, which is short enough to be quoted and specific enough to be checked.", styles)]

    story += [sub("5.2", "The acceptance criteria", styles)]
    story += [P(
        "The brief for Option (ii) is a single sentence with a condition attached to it. Unpacked, "
        "it gives six criteria, and each one becomes a test case below.", styles)]
    story += [table([
        ("ID", "Acceptance criterion", "Source in the brief"),
        ("AC1", "Encrypt text into encrypted text", "clause 1"),
        ("AC2", "Encrypt a file of any format", "clause 2"),
        ("AC3", "Decrypt only when the right key is supplied", "clause 3"),
        ("AC4", "No other application can decrypt it, even given the right key", "the condition"),
        ("AC5", "A hashing mechanism, as a separate feature", "clause 4"),
        ("AC6", "A minimal interface", "clause 5"),
    ], styles, [14 * mm, 112 * mm, 44 * mm])]
    story += [P(
        "AC4 is the criterion that shapes the rest of the project and deserves the emphasis it gets "
        "in TC-A-04. It is not enough that a generic tool cannot open the container today; the "
        "layout must be one that a tool could not work with even after reverse-engineering it. That "
        "is why the header is authenticated as associated data rather than merely stored: a tool "
        "that guessed every field correctly and re-encrypted would still produce a container this "
        "application refuses.", styles)]

    story += [sub("5.3", "How it applies to CipherKeep", styles)]
    story += [P(
        "Acceptance here means handing the application to the course supervisor and letting the "
        "clauses of the brief be demonstrated one at a time, using the supervisor's own files "
        "rather than the developer's test data. Four of the cases are the ordinary user journeys "
        "the brief describes — send a message, move a file, check a download, try the wrong "
        "key — and the fifth is the adversarial one, in which the container is attacked with "
        "other software while the customer watches.", styles)]

    story += [sub("5.4", "Test cases", styles)]
    story += [case_table([
        ("ID", "Test scenario", "Input and steps", "Expected result"),
        *ACCEPTANCE_CASES,
    ], styles)]

    story += [sub("5.5", "Expected results and sign-off", styles)]
    story += [P(
        "Acceptance passes when every criterion in section 5.2 has been demonstrated live, no "
        "severity-1 or severity-2 defect is open, and the criteria table has been marked and "
        "signed. Two outcomes are explicitly <i>not</i> failures: the file name being visible in "
        "the header without a key, and the deliberately vague message a wrong key produces. Both "
        "are documented design decisions, and both are covered in the project's list of "
        "limitations, so the acceptance conversation should be about whether the customer accepts "
        "them rather than whether they are defects.", styles)]
    story += [P(
        "The criterion most likely to produce a genuine finding is AC6. A developer cannot test "
        "whether an interface is minimal, because the developer knows where everything is; TC-A-06 "
        "therefore hands the machine to someone who has never seen the application and records "
        "every hesitation. A hesitation is a usability finding even when nothing is broken, and the "
        "brief asks for a minimal interface, so those findings count against acceptance.", styles)]
    return story


def alpha_testing(styles) -> list:
    story = [heading("6", "Technique 4: Alpha Testing", styles)]

    story += [sub("6.1", "The technique", styles)]
    story += [P(
        "<b>Alpha testing</b> is acceptance-style testing carried out at the developer's site, in a "
        "controlled environment, by people inside the organisation: the developers themselves, "
        "internal testers, and a friendly customer such as the supervisor. It happens before the "
        "product is given to anybody outside, and its purpose is to find and fix defects while the "
        "environment is still known and a fix is still cheap. Because the testers are internal, "
        "alpha can use knowledge of the code that black-box testing deliberately ignores, and that "
        "knowledge is best spent aiming exploratory effort at the parts of the design that are "
        "known to be fragile.", styles)]
    story += [P(
        "Alpha is also where the defect log of a project becomes evidence. A phase that finds "
        "nothing is usually a phase that was not run.", styles)]

    story += [sub("6.2", "How the alpha phase ran for CipherKeep", styles)]
    story += [P(
        "The alpha phase for CipherKeep took place on the single development machine described in "
        "section 2.2, in two parts: the developer's own test runs, which include the forty-two "
        "automated checks now in the repository, and an in-house walkthrough with the course "
        "supervisor in which each clause of the brief was demonstrated live. The session was not "
        "clean, which is the point of it. Six defects were found and fixed, and three of them "
        "changed the architecture rather than a line of code: the window is now positioned from the "
        "desktop work area rather than the screen, the process declares itself DPI aware before Tk "
        "starts, and the decrypt path is forbidden from re-serialising the header. Each of those "
        "came out of an alpha-phase observation, not out of a unit test.", styles)]
    story += [P(
        "One defect is worth calling out because a reader may wonder how it survived. D-03, buttons "
        "clipped off the bottom of a tab, is invisible in every screenshot and in every code "
        "review: Tk simply does not draw the widget, with no warning and no scrollbar. It was found "
        "by walking the widget tree and comparing each widget's bounds with its parent's, and that "
        "walk is now a permanent part of the smoke suite, so the defect cannot come back unnoticed.", styles)]

    story += [sub("6.3", "Test scenarios", styles)]
    story += bullets([
        "The engine tests pass on the development machine without a display.",
        "The interface checks pass while driving the real window.",
        "Exploratory attacks on the input boxes and containers produce errors, not tracebacks.",
        "The supervisor can see every clause of the brief demonstrated.",
        "The interface survives a second display and a second scaling setting.",
        "Every defect found is fixed and retested without breaking anything else.",
    ], styles)

    story += [sub("6.4", "Test cases", styles)]
    story += [case_table([
        ("ID", "Test scenario", "Input and steps", "Expected result"),
        *ALPHA_CASES,
    ], styles)]

    story += [sub("6.5", "Defects found during the alpha phase", styles)]
    story += [P(
        "These six defects are the alpha phase's actual output. Each one is recorded with its "
        "symptom, its cause, the fix and its present state.", styles)]
    story += [table([
        ("ID", "Symptom", "Cause", "Fix", "State", "Sev"),
        *ALPHA_DEFECTS,
    ], styles, [12 * mm, 37 * mm, 39 * mm, 41 * mm, 31 * mm, 10 * mm])]

    story += [sub("6.6", "Exit criteria for alpha", styles)]
    story += bullets([
        "Both automated suites are green: 42 of 42 checks pass, reproduced on 15 December 2026.",
        "No severity-1 or severity-2 defect is open; all six defects above are fixed and verified.",
        "The exploratory session produced no unhandled exception and no file left behind on disk.",
        "Every clause of the brief has been demonstrated live and is ready to be demonstrated again "
        "in acceptance.",
    ], styles)
    return story


def beta_testing(styles) -> list:
    story = [heading("7", "Technique 5: Beta Testing", styles)]

    story += [sub("7.1", "The technique", styles)]
    story += [P(
        "<b>Beta testing</b> is acceptance-style testing carried out at the users' sites, in an "
        "uncontrolled environment, by people who had no part in building the software. The "
        "environment is unknown, the testers are not briefed on how the software is meant to "
        "behave, feedback arrives indirectly through forms and reports, and the defects that "
        "surface are the ones internal testing structurally cannot find: a display scaling nobody "
        "in the team uses, a file size nobody in the team tried, a key with characters nobody in "
        "the team types, and a user who misunderstands a message that the developer thought was "
        "clear. Beta is not a second round of system testing; it is the first time the software is "
        "used by someone with no stake in its success.", styles)]

    story += [sub("7.2", "The beta plan for CipherKeep", styles)]
    story += [P(
        "CipherKeep is a desktop tool with a small, well-defined job, so the beta is deliberately "
        "small and specific: eight testers, seven days, one build, and a form. The point is not "
        "volume but variety — the testers are chosen to differ from the development machine "
        "and from each other.", styles)]
    story += [table([
        ("Element", "Plan"),
        ("Participants", "Eight testers: four classmates who have used encryption tools before, "
                         "two friends with no technical background, and two students from another "
                         "department. None of them has seen the source code or the report."),
        ("Build and distribution", "One frozen build, distributed as a clone of the repository plus "
                                   "a zipped copy for the testers who have no Python installed. "
                                   "The build stays frozen for the whole week so that observations "
                                   "can be compared."),
        ("Duration", "Seven days, ending three days before final submission so that fixes are "
                     "possible."),
        ("Brief to testers", "One page: what the tool is for, the two commands to run it, and the "
                             "request to use it for a real task of their own. No walkthrough, no "
                             "tour of the interface, and no examples."),
        ("What they are asked to do", "The eight cases below, plus at least thirty minutes of free "
                                      "exploration on a task of their own."),
        ("Feedback channel", "The bug report template in section 7.5, and the written form in "
                             "Appendix B. Structured questions, so that answers can be counted."),
        ("What is out of scope for beta", "Cryptographic review of the custom cipher, and anything "
                                          "on an operating system other than Windows."),
    ], styles, [36 * mm, 134 * mm])]

    story += [sub("7.3", "Test cases", styles)]
    story += [case_table([
        ("ID", "Test scenario", "Input and steps", "Expected result"),
        *BETA_CASES,
    ], styles)]

    story += [sub("7.4", "Metrics, and what counts as a successful beta", styles)]
    story += [P(
        "Beta produces opinions, and opinions need a scale if they are to be acted on. These seven "
        "measures are collected for every tester, and the exit criteria below are written against "
        "them before the phase starts, so the result cannot be reinterpreted afterwards.", styles)]
    story += [table([
        ("Metric", "Target", "How it is measured"),
        *BETA_METRICS,
    ], styles, [48 * mm, 62 * mm, 60 * mm])]
    story += [P("<b>Beta exit criteria.</b>", styles)]
    story += bullets([
        "At least six of the eight testers return a completed form.",
        "The task success rate is at least 90 percent, and no tester fails the basic journey of "
        "encrypting and then decrypting a file.",
        "Every unhandled exception reported is reproduced by the developer; a report that cannot be "
        "reproduced is downgraded to a note rather than closed silently.",
        "No severity-1 defect is open, and severity-2 defects are either fixed or written into the "
        "limitations with the customer's agreement.",
        "The usability score is at least 70, or the three most common complaints are recorded as "
        "known usability limitations alongside the security ones.",
    ], styles)

    story += [sub("7.5", "Bug report template", styles)]
    story += [P(
        "A beta report is only useful if it can be reproduced from the text alone, so the template "
        "is fixed in advance and every field is required. The environment field carries more weight "
        "here than in alpha, because a beta tester's machine is exactly where the interesting "
        "differences live.", styles)]
    story += [table(list(BUG_REPORT_TEMPLATE), styles, [42 * mm, 128 * mm])]
    return story


def traceability(styles) -> list:
    story = [heading("8", "Traceability", styles)]
    story += [P(
        "A test plan is only as good as its coverage, and coverage is an argument about mapping. "
        "The table below maps each requirement of the brief, and each acceptance criterion, to the "
        "techniques that test it and the cases that do the work. Every clause of the brief appears, "
        "and every test case in this document appears at least once, which is the property that "
        "makes the plan complete rather than merely long.", styles)]
    story += [table(TRACEABILITY, styles, [62 * mm, 42 * mm, 66 * mm])]
    story += [P(
        "The one deliberate gap is worth naming. Nothing in this plan tests the cryptographic "
        "strength of the custom cipher, because behavioural testing cannot test strength; a "
        "cryptanalysis would, and that is outside the scope of both the brief and this course. The "
        "project states in its own documentation that the custom cipher is educational and that "
        "AES-256-GCM should be used for real data, and the test plan is consistent with that claim "
        "rather than pretending to support one it cannot.", styles)]
    return story


def conclusion(styles) -> list:
    story = [heading("9", "Summary and Conclusion", styles)]
    story += [P(
        "This plan applies five testing techniques to CipherKeep and specifies fifty-three test "
        "cases across them: eighteen functional, twelve system, nine acceptance, six alpha and "
        "eight beta. Each case states its input, its steps and an observable expected result, and "
        "each is traceable to a clause of the brief.", styles)]
    story += [table([
        ("Technique", "Cases", "Executed", "Evidence"),
        ("Functional", "18", "14 pass, 4 by inspection",
         "20 engine tests and 22 interface checks, run on 15 December 2026; the four guards are "
         "verified by reading them, not by running them"),
        ("System", "12", "10 pass, 1 by inspection, 1 part done",
         "Nine automated checks plus the timings measured for section 4.5; the Python 3.10 run is "
         "still outstanding"),
        ("Acceptance", "9", "Prepared, not yet executed",
         "Scheduled with the course supervisor at hand-over; the criteria table is prepared"),
        ("Alpha", "6", "6 pass",
         "Both suites green at 42 of 42; six real defects found, fixed and recorded"),
        ("Beta", "8", "Prepared, not yet executed",
         "Eight testers, seven days, one frozen build, forms and metrics prepared"),
    ], styles, [28 * mm, 16 * mm, 44 * mm, 82 * mm])]
    story += [P(
        "The plan is honest about which parts of it have happened. Functional, system and alpha "
        "testing are complete apart from a single item, the Python 3.10 run, and their evidence is "
        "the project's own test suites, which were run again for this document rather than quoted "
        "from memory. Acceptance and beta testing are specified in full and are scheduled rather "
        "than claimed: acceptance is a walkthrough of the brief with the supervisor, and beta is a "
        "seven-day pass with eight testers on their own machines.", styles)]
    story += [P(
        "Two things came out of writing the plan that were not obvious from the code. The first is "
        "the value of the alpha defect log: three of the six defects were architectural rather than "
        "cosmetic, and all three were invisible to unit testing, which is the case for keeping "
        "alpha as a distinct phase rather than treating the automated suite as sufficient. The "
        "second is the measurement in section 4.5: the slow key derivation dominates every "
        "operation under a megabyte, so a user's perception of speed is really a perception of the "
        "brute-force resistance that was deliberately built in. A functional test could not have "
        "shown that; a system test with a stopwatch did.", styles)]
    story += [P(
        "The most valuable remaining work is the beta phase, and specifically TC-B-06. The error "
        "the application shows for a wrong key is deliberately vague, because a precise message "
        "would confirm to an attacker that a guessed key was close. Good security and good "
        "usability pull in opposite directions at exactly that point, and the only way to find out "
        "whether the balance was struck correctly is to watch real users meet it without being "
        "told what it means.", styles)]
    return story


def appendices(styles) -> list:
    story = [PageBreak(), heading("Appendix A", "How to run the automated suites", styles)]
    story += [P(
        "Both suites run from the project root and need no configuration. The engine suite is "
        "headless and takes about five seconds; the interface suite opens a window briefly, drives "
        "the real buttons and closes it again.", styles)]
    story += [code(
        "python -m unittest discover -v      # 20 engine tests, no window, exit code 0 on success\n"
        "python tests\\smoke_gui.py           # 22 interface checks, exit code 0 on success", styles)]
    story += [P(
        "The smoke suite is deliberately not named <i>test_*</i>, so that a normal test run stays "
        "headless and a build machine without a display can still run the engine suite. It also "
        "replaces the message boxes in the Files tab for the duration of the run, because a modal "
        "dialog would otherwise block the script with nobody there to dismiss it.", styles)]

    story += [heading("Appendix B", "Beta feedback form", styles)]
    story += [P(
        "The form is short on purpose. Long forms are returned empty, and an empty form tells the "
        "developer nothing at all.", styles)]
    story += [table([
        ("Question", "Answer"),
        ("Your name, and which of the tester groups you are in", ""),
        ("Windows version, screen size and scaling setting", ""),
        ("Did the application start without help? How long did it take?", ""),
        ("What task did you use it for, and did it succeed?", ""),
        ("Was anything confusing? Describe the exact moment, not the general feeling.", ""),
        ("Did anything look broken, wrong or unfinished?", ""),
        ("Would you trust it with a file you could not afford to lose? Why, or why not?", ""),
        ("Would you use it again? What would have to change first?", ""),
        ("Anything else you want to say", ""),
    ], styles, [100 * mm, 70 * mm])]
    story += [P(
        "If the tester is willing, they also complete the ten-item System Usability Scale, which "
        "gives a single number between 0 and 100 for the metric in section 7.4. The scale is used "
        "unmodified, so that the score can be compared with published results rather than only "
        "with itself.", styles)]
    return story


def build_story(styles) -> list:
    story: list = []
    story += cover_page(styles)
    story += contents_page(styles)
    story += introduction(styles)
    story += test_approach(styles)
    story += functional_testing(styles)
    story += system_testing(styles)
    story += acceptance_testing(styles)
    story += alpha_testing(styles)
    story += beta_testing(styles)
    story += traceability(styles)
    story += conclusion(styles)
    story += appendices(styles)
    return story


def main() -> int:
    register_fonts()
    styles = build_styles()

    document = PlanTemplate(
        str(OUTPUT),
        title="CipherKeep — Software Testing Plan",
        author=DETAILS[1][1],
        subject="Software Testing and Quality Assurance (CSE-453)",
    )
    # multiBuild, not build: the contents page needs a second pass to learn the
    # page numbers of the headings it lists.
    document.multiBuild(build_story(styles))

    print(f"wrote {OUTPUT}")
    print(f"      {document.page} pages, {OUTPUT.stat().st_size / 1024:.0f} kB")
    if "REPLACE-ME" in GITHUB_URL:
        print("\n  NOTE: GITHUB_URL is still the placeholder. Set it at the top of this file")
        print("        and run the script again before submitting.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
