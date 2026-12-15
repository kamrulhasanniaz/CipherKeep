"""Build the project report as a PDF.

Run from the project root::

    python docs/make_report.py

Writes ``CipherKeep-Project-Report.pdf`` next to ``main.py``.

The figures in ``docs/figures/`` are produced by ``docs/make_figures.py``;
regenerate them first if the interface has changed.
"""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIGURE_DIR = PROJECT_ROOT / "docs" / "figures"
OUTPUT = PROJECT_ROOT / "CipherKeep-Project-Report.pdf"

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

INK = colors.HexColor("#1f2328")
MUTED = colors.HexColor("#57606a")
ACCENT = colors.HexColor("#1a4d8f")
RULE = colors.HexColor("#c9d3dd")
CODE_BG = colors.HexColor("#f2f5f8")
CODE_LINE = colors.HexColor("#ccd6e0")
TABLE_ALT = colors.HexColor("#f4f7fa")

# --------------------------------------------------------------------------
# Fonts -- fall back to the built-ins if the system fonts are missing
# --------------------------------------------------------------------------

FONTS = {
    "Body": ("segoeui.ttf", "Helvetica"),
    "Body-Bold": ("segoeuib.ttf", "Helvetica-Bold"),
    "Body-Italic": ("segoeuii.ttf", "Helvetica-Oblique"),
    "Body-BoldItalic": ("segoeuiz.ttf", "Helvetica-BoldOblique"),
    "Mono": ("consola.ttf", "Courier"),
    "Mono-Bold": ("consolab.ttf", "Courier-Bold"),
}


def register_fonts() -> None:
    windows = Path("C:/Windows/Fonts")
    for name, (filename, fallback) in FONTS.items():
        path = windows / filename
        if path.is_file():
            try:
                pdfmetrics.registerFont(TTFont(name, str(path)))
                continue
            except Exception:
                pass
        pdfmetrics.registerFont(TTFont(name, fallback))
    pdfmetrics.registerFontFamily(
        "Body",
        normal="Body",
        bold="Body-Bold",
        italic="Body-Italic",
        boldItalic="Body-BoldItalic",
    )


# --------------------------------------------------------------------------
# Styles
# --------------------------------------------------------------------------

def build_styles() -> dict[str, ParagraphStyle]:
    return {
        "Title": ParagraphStyle(
            "Title", fontName="Body-Bold", fontSize=30, leading=35,
            textColor=ACCENT, alignment=TA_CENTER, spaceAfter=4,
        ),
        "Subtitle": ParagraphStyle(
            "Subtitle", fontName="Body", fontSize=13.5, leading=19,
            textColor=MUTED, alignment=TA_CENTER, spaceAfter=2,
        ),
        "TitleMeta": ParagraphStyle(
            "TitleMeta", fontName="Body", fontSize=9.5, leading=14,
            textColor=MUTED, alignment=TA_CENTER,
        ),
        "H1": ParagraphStyle(
            "H1", fontName="Body-Bold", fontSize=16, leading=20,
            textColor=ACCENT, spaceBefore=16, spaceAfter=7,
        ),
        "H2": ParagraphStyle(
            "H2", fontName="Body-Bold", fontSize=11.8, leading=15,
            textColor=INK, spaceBefore=11, spaceAfter=4,
        ),
        "H3": ParagraphStyle(
            "H3", fontName="Body-Bold", fontSize=10.2, leading=13.5,
            textColor=colors.HexColor("#33414f"), spaceBefore=8, spaceAfter=3,
        ),
        "Body": ParagraphStyle(
            "Body", fontName="Body", fontSize=9.7, leading=14.6,
            textColor=INK, alignment=TA_JUSTIFY, spaceAfter=6,
        ),
        "Bullet": ParagraphStyle(
            "Bullet", fontName="Body", fontSize=9.7, leading=14.2,
            textColor=INK, leftIndent=13, bulletIndent=3, spaceAfter=2.5,
        ),
        "Caption": ParagraphStyle(
            "Caption", fontName="Body-Italic", fontSize=8.6, leading=11.5,
            textColor=MUTED, alignment=TA_CENTER, spaceBefore=4, spaceAfter=10,
        ),
        "Code": ParagraphStyle(
            "Code", fontName="Mono", fontSize=7.8, leading=9.9,
            textColor=INK, backColor=CODE_BG, borderColor=CODE_LINE,
            borderWidth=0.5, borderPadding=5, spaceBefore=4, spaceAfter=8,
        ),
        "TableCell": ParagraphStyle(
            "TableCell", fontName="Body", fontSize=8.8, leading=11.8,
            textColor=INK,
        ),
        "TableCellBold": ParagraphStyle(
            "TableCellBold", fontName="Body-Bold", fontSize=8.8, leading=11.8,
            textColor=INK,
        ),
        "TableHead": ParagraphStyle(
            "TableHead", fontName="Body-Bold", fontSize=8.8, leading=11.8,
            textColor=colors.white,
        ),
        "TOC1": ParagraphStyle(
            "TOC1", fontName="Body-Bold", fontSize=10, leading=16,
            textColor=INK, spaceBefore=3,
        ),
        "TOC2": ParagraphStyle(
            "TOC2", fontName="Body", fontSize=9.2, leading=14,
            textColor=MUTED, leftIndent=16,
        ),
    }


# --------------------------------------------------------------------------
# Document template -- running footer and table-of-contents notifications
# --------------------------------------------------------------------------

class ReportTemplate(BaseDocTemplate):
    """A4 with a footer, and headings that register themselves with the TOC."""

    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, pagesize=A4, **kwargs)
        width, height = A4
        margin = 20 * mm

        frame = Frame(
            margin, margin, width - 2 * margin, height - 2 * margin - 8 * mm,
            id="content", showBoundary=0,
        )
        self.addPageTemplates([PageTemplate(id="main", frames=[frame],
                                            onPage=self._decorate)])

    def _decorate(self, canvas, doc) -> None:
        width, height = A4
        margin = 20 * mm
        canvas.saveState()

        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.4)
        canvas.line(margin, height - margin + 5 * mm,
                    width - margin, height - margin + 5 * mm)

        canvas.setFont("Body", 7.6)
        canvas.setFillColor(MUTED)
        canvas.drawString(margin, height - margin + 7 * mm,
                          "CipherKeep \u2014 Secure Text and File Encryption")
        canvas.drawRightString(width - margin, height - margin + 7 * mm,
                               "Project Report")

        canvas.line(margin, margin - 5 * mm, width - margin, margin - 5 * mm)
        canvas.drawString(margin, margin - 10 * mm,
                          "CipherKeep 1.0")
        canvas.drawRightString(width - margin, margin - 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    def afterFlowable(self, flowable) -> None:
        if not isinstance(flowable, Paragraph):
            return
        style = flowable.style.name
        text = flowable.getPlainText()
        # The Contents heading should not list itself.
        if text.strip().lower() == "contents":
            return
        if style == "H1":
            self.notify("TOCEntry", (0, text, self.page))
        elif style == "H2":
            self.notify("TOCEntry", (1, text, self.page))


# --------------------------------------------------------------------------
# Small content helpers
# --------------------------------------------------------------------------

def P(text: str, styles, style: str = "Body"):
    return Paragraph(text, styles[style])


def bullets(items, styles):
    return [Paragraph(f"\u2022&nbsp;&nbsp;{item}", styles["Bullet"]) for item in items]


def code(snippet: str, styles):
    return Preformatted(snippet.strip("\n"), styles["Code"])


def table(rows, styles, widths, *, align_left=True):
    """A styled table whose first row is a header."""
    data = [
        [Paragraph(cell, styles["TableHead"]) for cell in rows[0]]
    ] + [
        [Paragraph(cell, styles["TableCell"]) for cell in row] for row in rows[1:]
    ]

    style = [
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, ACCENT),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    for row in range(1, len(data)):
        if row % 2 == 0:
            style.append(("BACKGROUND", (0, row), (-1, row), TABLE_ALT))

    result = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    result.setStyle(TableStyle(style))
    return result


def figure(name: str, caption: str, styles, *, width=165 * mm):
    path = FIGURE_DIR / name
    if not path.is_file():
        return [P(f"<i>[missing figure: {name}]</i>", styles, "Caption")]

    from PIL import Image as PILImage

    with PILImage.open(path) as probe:
        ratio = probe.height / probe.width

    image = Image(str(path), width=width, height=width * ratio)
    return [image, P(caption, styles, "Caption")]


# --------------------------------------------------------------------------
# Diagrams, drawn with reportlab primitives so they stay sharp
# --------------------------------------------------------------------------

def diagram_container(styles, width=520, height=118):
    from reportlab.graphics.shapes import Drawing, Rect, String, Line

    d = Drawing(width, height)
    boxes = [
        (4, 74, "CIPK", "magic", "#1a4d8f", 74),
        (80, 52, "len", "4 bytes", "#2f6fb5", 46),
        (128, 246, "header (JSON)", "cipher, KDF, salt, nonce, name, size", "#4b8fd4", 240),
        (370, 146, "ciphertext", "the actual payload", "#7fb2e2", 128),
    ]

    for x, w, title, note, fill, _ in boxes:
        d.add(Rect(x, 48, w, 34, fillColor=colors.HexColor(fill),
                   strokeColor=ACCENT, strokeWidth=0.7, rx=2, ry=2))
        d.add(String(x + w / 2, 63, title, fontName="Body-Bold", fontSize=8,
                     fillColor=colors.white, textAnchor="middle"))
        d.add(String(x + w / 2, 35, note, fontName="Body", fontSize=6.4,
                     fillColor=MUTED, textAnchor="middle"))

    # Only the header is associated data. The ciphertext is authenticated by
    # the tag instead -- a different mechanism, so it gets its own bracket.
    d.add(Line(128, 92, 368, 92, strokeColor=ACCENT, strokeWidth=0.8,
               strokeDashArray=[2, 2]))
    d.add(String(248, 95, "header \u2014 authenticated as associated data",
                 fontName="Body-Bold", fontSize=6.2, fillColor=ACCENT,
                 textAnchor="middle"))

    d.add(Line(370, 92, 516, 92, strokeColor=colors.HexColor("#1f7a4d"),
               strokeWidth=0.8, strokeDashArray=[2, 2]))
    d.add(String(443, 95, "ciphertext \u2014 authenticated by the tag",
                 fontName="Body-Bold", fontSize=6.2,
                 fillColor=colors.HexColor("#1f7a4d"), textAnchor="middle"))

    return [d, P("Figure 3 \u2014 The .ck container layout. The header is "
                 "readable without the key, but it cannot be altered without "
                 "detection.", styles, "Caption")]


def diagram_kdf(styles, width=520, height=150):
    from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

    d = Drawing(width, height)

    def box(x, y, w, h, text, fill, text_colour=colors.white, size=7.6):
        d.add(Rect(x, y, w, h, fillColor=fill, strokeColor=ACCENT,
                   strokeWidth=0.7, rx=2, ry=2))
        d.add(String(x + w / 2, y + h / 2 - 2.6, text, fontName="Body-Bold",
                     fontSize=size, fillColor=text_colour, textAnchor="middle"))

    def arrow(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=0.8))
        d.add(Polygon([x2, y2, x2 - 5, y2 + 2.6, x2 - 5, y2 - 2.6],
                      fillColor=MUTED, strokeColor=MUTED))

    box(4, 62, 84, 30, "key (k)", colors.HexColor("#1a4d8f"))
    box(102, 62, 118, 30, "scrypt / PBKDF2", colors.HexColor("#2f6fb5"))
    box(234, 62, 92, 30, "64 bytes", colors.HexColor("#4b8fd4"))

    d.add(String(161, 46, "+ random salt", fontName="Body", fontSize=6.6,
                 fillColor=MUTED, textAnchor="middle"))

    arrow(88, 77, 102, 77)
    arrow(220, 77, 234, 77)
    arrow(326, 77, 350, 77)
    d.add(Line(350, 77, 350, 108, strokeColor=MUTED, strokeWidth=0.8))
    d.add(Line(350, 77, 350, 46, strokeColor=MUTED, strokeWidth=0.8))
    arrow(350, 108, 372, 108)
    arrow(350, 46, 372, 46)

    box(372, 93, 142, 30, "encryption key (32 B)", colors.HexColor("#1f7a4d"), size=7.2)
    box(372, 31, 142, 30, "MAC key (32 B)", colors.HexColor("#8a5a00"), size=7.2)

    d.add(String(350, 128, "split", fontName="Body", fontSize=6.6,
                 fillColor=MUTED, textAnchor="middle"))
    return [d, P("Figure 2 \u2014 From key (k) to a key pair. "
                 "One key is never used for two jobs.", styles, "Caption")]


def diagram_architecture(styles, width=520, height=196):
    from reportlab.graphics.shapes import Drawing, Rect, String, Line

    d = Drawing(width, height)

    d.add(Rect(4, 4, 512, 84, fillColor=colors.HexColor("#eef4fb"),
               strokeColor=colors.HexColor("#a9c6e6"), strokeWidth=0.7,
               rx=3, ry=3))
    d.add(String(14, 74, "ui/  \u2014  the interface  (no cryptography)",
                 fontName="Body-Bold", fontSize=7.8, fillColor=ACCENT))

    for i, label in enumerate(("app.py", "text_tab.py", "file_tab.py",
                               "hash_tab.py", "theme.py", "widgets.py")):
        x = 14 + i * 82
        d.add(Rect(x, 30, 74, 26, fillColor=colors.white, strokeColor=ACCENT,
                   strokeWidth=0.6, rx=2, ry=2))
        d.add(String(x + 37, 40, label, fontName="Mono", fontSize=6.4,
                     fillColor=INK, textAnchor="middle"))

    d.add(Rect(4, 100, 512, 88, fillColor=colors.HexColor("#eef7f1"),
               strokeColor=colors.HexColor("#a8d6bd"), strokeWidth=0.7,
               rx=3, ry=3))
    d.add(String(14, 172, "cipherkeep/  \u2014  the engine  (no tkinter)",
                 fontName="Body-Bold", fontSize=7.8, fillColor=colors.HexColor("#1f7a4d")))

    for i, label in enumerate(("container.py", "ciphers.py", "kdf.py",
                               "hashing.py", "errors.py")):
        x = 14 + i * 99
        d.add(Rect(x, 126, 90, 26, fillColor=colors.white,
                   strokeColor=colors.HexColor("#1f7a4d"),
                   strokeWidth=0.6, rx=2, ry=2))
        d.add(String(x + 45, 136, label, fontName="Mono", fontSize=6.4,
                     fillColor=INK, textAnchor="middle"))

    for x in (52, 216, 380, 462):
        d.add(Line(x, 88, x, 100, strokeColor=MUTED, strokeWidth=0.7))
        d.add(Line(x - 3, 96, x, 100, strokeColor=MUTED, strokeWidth=0.7))
        d.add(Line(x + 3, 96, x, 100, strokeColor=MUTED, strokeWidth=0.7))
    d.add(String(258, 92, "public API only", fontName="Body", fontSize=6.4,
                 fillColor=MUTED, textAnchor="middle"))

    return [d, P("Figure 1 \u2014 Layering. The arrow only ever points one way.",
                 styles, "Caption")]


# --------------------------------------------------------------------------
# The report
# --------------------------------------------------------------------------

def build_story(styles) -> list:
    story: list = []

    # -- title page --------------------------------------------------------
    story += [
        Spacer(1, 42 * mm),
        P("CipherKeep", styles, "Title"),
        P("Secure Text and File Encryption", styles, "Subtitle"),
        Spacer(1, 4 * mm),
        P("Project Report", styles, "Subtitle"),
        Spacer(1, 12 * mm),
    ]

    # A rule the student can write on, rather than an empty cell that reads
    # as a rendering fault.
    fill_line = "<font color='#c9d3dd'>" + "\u2014" * 25 + "</font>"

    details = Table(
        [
            [Paragraph("<b>Project</b>", styles["TableCell"]),
             Paragraph("Option (ii) \u2014 an encryption and hashing application",
                       styles["TableCell"])],
            [Paragraph("<b>Student</b>", styles["TableCell"]),
             Paragraph(fill_line, styles["TableCell"])],
            [Paragraph("<b>Student ID</b>", styles["TableCell"]),
             Paragraph(fill_line, styles["TableCell"])],
            [Paragraph("<b>Course</b>", styles["TableCell"]),
             Paragraph(fill_line, styles["TableCell"])],
            [Paragraph("<b>Institution</b>", styles["TableCell"]),
             Paragraph(fill_line, styles["TableCell"])],
            [Paragraph("<b>Language</b>", styles["TableCell"]),
             Paragraph("Python 3 (tkinter, cryptography)", styles["TableCell"])],
            [Paragraph("<b>Date</b>", styles["TableCell"]),
             Paragraph("15 December 2026", styles["TableCell"])],
        ],
        colWidths=[32 * mm, 100 * mm], hAlign="CENTER",
    )
    details.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
        ("BOX", (0, 0), (-1, -1), 0.6, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(details)

    story.append(NextPageTemplate("main"))
    story.append(PageBreak())

    # -- contents ----------------------------------------------------------
    story += [P("Contents", styles, "H1")]
    toc = TableOfContents()
    toc.levelStyles = [styles["TOC1"], styles["TOC2"]]
    toc.dotsMinLevel = 0
    story += [toc, PageBreak()]

    # =====================================================================
    story += [P("1&nbsp;&nbsp;Introduction", styles, "H1")]

    story += [P("1.1&nbsp;&nbsp;The brief", styles, "H2")]
    story += [P(
        "The project offers two options. This report describes the second: "
        "<i>an application with a minimal interface which encrypts text and "
        "files into encrypted text or files, which decrypts them only when the "
        "right key (k) is supplied, and which includes a hashing mechanism as "
        "a separate feature.</i>", styles)]
    story += [P(
        "The brief adds one further condition that shapes much of the design: "
        "<b>no other application may decrypt the file, even when it is given "
        "the right key.</b> A generic tool that knows the key must still fail, "
        "so the output format cannot be a standard one.", styles)]

    story += [P("1.2&nbsp;&nbsp;What was built", styles, "H2")]
    story += [P(
        "<b>CipherKeep</b> is a desktop application written in Python. It "
        "presents three tabs:", styles)]
    story += bullets([
        "<b>Text</b> \u2014 encrypt a message into base64 cipher text, and "
        "decrypt it back.",
        "<b>Files</b> \u2014 encrypt any file (image, document, archive, "
        "binary) into a <font name='Mono' size='8.5'>.ck</font> container, "
        "and restore it.",
        "<b>Hash</b> \u2014 ten digest algorithms, keyed digests (HMAC), and "
        "correct password storage.",
    ], styles)
    story += [P(
        "Three cipher engines are selectable: AES-256-GCM, a custom cipher "
        "built from scratch for this project, and a hybrid that layers the two. "
        "Key derivation uses scrypt or PBKDF2. Every container is written in a "
        "private format that no other tool can read.", styles)]

    story += [P("1.3&nbsp;&nbsp;Running the application", styles, "H2")]
    story += [code("""
cd "E:\\Cyber project"
python -m pip install -r requirements.txt
python main.py
""", styles)]
    story += [P(
        "The only third-party requirement is the <font name='Mono' size='8.5'>"
        "cryptography</font> package. The interface uses tkinter and the "
        "hashing uses <font name='Mono' size='8.5'>hashlib</font>, both of "
        "which ship with Python.", styles)]

    # =====================================================================
    story += [P("2&nbsp;&nbsp;Requirements Analysis", styles, "H1")]

    story += [P("2.1&nbsp;&nbsp;Mapping the brief to the implementation", styles, "H2")]
    story += [P(
        "Every clause of the brief is listed below against the code that "
        "satisfies it and the test that demonstrates it. The tests are named "
        "as they appear in the test suite.", styles)]

    story += [table([
        ["Requirement", "Implementation", "Evidence"],
        ["Encrypt text into encrypted text",
         "ui/text_tab.py \u2014 UTF-8 encoded, sealed, then base64",
         "smoke_gui.py: <i>round trip recovers the text</i>"],
        ["Encrypt a file of any format",
         "ui/file_tab.py, cipherkeep/container.py \u2014 files are read as raw "
         "bytes, so the format is irrelevant",
         "test_core.py: <i>binary file round trip</i> (200 kB of random bytes)"],
        ["Decrypt with the right key (k)",
         "cipherkeep/ciphers.py \u2014 every engine verifies an authentication "
         "tag before returning any plaintext",
         "test_core.py: <i>all algorithms round trip</i>"],
        ["A wrong key must not decrypt",
         "Each engine authenticates; a wrong key fails the check",
         "test_core.py: <i>wrong password is rejected</i> \u2014 every cipher"],
        ["No other application can decrypt it, even with the key",
         "A private <font name='Mono' size='8'>.ck</font> format whose header "
         "is authenticated as associated data",
         "test_core.py: <i>tampered header is detected</i>"],
        ["Include a hashing mechanism, separately",
         "cipherkeep/hashing.py and ui/hash_tab.py",
         "test_core.py: <i>known vectors</i>, <i>HMAC RFC 4231</i>, "
         "<i>password round trip</i>"],
        ["A minimal interface",
         "Three tabs, no configuration files, no accounts",
         "\u2014"],
    ], styles, [46 * mm, 74 * mm, 50 * mm])]

    story += [P("2.2&nbsp;&nbsp;The decision that follows from the brief", styles, "H2")]
    story += [P(
        "The phrase <i>no other application can decrypt your file even with the "
        "right key</i> rules out writing a standard archive. It cannot be "
        "satisfied by choosing a strong cipher alone, because a strong cipher "
        "wrapped in a documented format (say, OpenSSL's salted format) can be "
        "opened by anything that implements that format.", styles)]
    story += [P(
        "What actually makes the condition true is that the file is a private "
        "container whose <b>header is authenticated</b>. Knowing the key is not "
        "enough: a tool must also reproduce this exact layout, and must then "
        "produce a header whose authentication tag matches. The design is "
        "described in section 4.3.", styles)]

    # =====================================================================
    story += [P("3&nbsp;&nbsp;System Design", styles, "H1")]

    story += [P("3.1&nbsp;&nbsp;Layering", styles, "H2")]
    story += [P(
        "The program is split into two packages that do not know about each "
        "other. <font name='Mono' size='8.5'>cipherkeep/</font> is the engine: "
        "it imports no GUI code and can be exercised without a display. "
        "<font name='Mono' size='8.5'>ui/</font> is the interface: it imports "
        "no cryptography library and never manipulates a key directly.", styles)]
    story += diagram_architecture(styles)
    story += [P(
        "The separation is not cosmetic. It means the twenty engine tests run "
        "in five seconds with no window on screen, and it means a mistake in "
        "the interface cannot weaken the cryptography — the worst it can do "
        "is pass the wrong string to a function that will reject it.", styles)]

    story += [P("3.2&nbsp;&nbsp;Module responsibilities", styles, "H2")]
    story += [table([
        ["Module", "Responsibility"],
        ["<font name='Mono' size='8'>cipherkeep/kdf.py</font>",
         "Turns key (k) into 64 bytes of key material with scrypt or PBKDF2, "
         "using a fresh random salt each time; splits it into two keys."],
        ["<font name='Mono' size='8'>cipherkeep/ciphers.py</font>",
         "The three cipher engines. A single <font name='Mono' size='8'>"
         "encrypt()</font> / <font name='Mono' size='8'>decrypt()</font> pair "
         "so the container can treat them interchangeably."],
        ["<font name='Mono' size='8'>cipherkeep/container.py</font>",
         "The <font name='Mono' size='8'>.ck</font> format: building the "
         "header, framing, and the byte-level and file-level entry points."],
        ["<font name='Mono' size='8'>cipherkeep/hashing.py</font>",
         "Digests, HMAC, and PBKDF2 password storage. Fully independent of the "
         "encryption engine."],
        ["<font name='Mono' size='8'>cipherkeep/errors.py</font>",
         "One small exception hierarchy, so callers can catch a single base "
         "class while tests can still distinguish the cases."],
        ["<font name='Mono' size='8'>ui/app.py</font>",
         "The window: header, tab strip, status bar, work-area fitting."],
        ["<font name='Mono' size='8'>ui/theme.py</font>",
         "Colours, fonts and the whole ttk style sheet."],
        ["<font name='Mono' size='8'>ui/widgets.py</font>",
         "Widgets shared by the tabs, plus the work-area query."],
        ["<font name='Mono' size='8'>ui/dpi.py</font>",
         "Declares the process DPI aware so text is not stretched."],
    ], styles, [58 * mm, 112 * mm])]

    story += [P("3.3&nbsp;&nbsp;Encrypting a file, step by step", styles, "H2")]
    story += [P(
        "The sequence below is the whole of the encryption path. It is worth "
        "following in the order written, because each step depends on the one "
        "before it.", styles)]

    story += [table([
        ["#", "Step", "Detail"],
        ["1", "Generate a salt",
         "32 random bytes from the operating system. This is new for every "
         "file, which is what stops two identical files producing identical "
         "cipher text."],
        ["2", "Derive key material",
         "scrypt stretches key (k) and the salt into 64 bytes. This takes "
         "about 80 ms and 32 MiB, deliberately."],
        ["3", "Split the material",
         "The first 32 bytes become the encryption key; the second 32 become "
         "the MAC key."],
        ["4", "Generate a nonce",
         "12 random bytes for the cipher."],
        ["5", "Build the header",
         "A JSON object recording the cipher, the KDF and its cost parameters, "
         "the salt, the nonce, the original file name and size."],
        ["6", "Serialise the header",
         "Canonical JSON — sorted keys, no spaces. These exact bytes "
         "become the associated data."],
        ["7", "Encrypt",
         "<font name='Mono' size='8'>encrypt(algorithm, keys, nonce, "
         "plaintext, aad=header_bytes)</font>"],
        ["8", "Frame",
         "Magic, header length, header bytes, cipher text."],
    ], styles, [8 * mm, 38 * mm, 124 * mm])]

    # =====================================================================
    story += [P("4&nbsp;&nbsp;Cryptographic Design", styles, "H1")]

    story += [P("4.1&nbsp;&nbsp;From a key to a key pair", styles, "H2")]
    story += [P(
        "A password is never used as a key directly. Two things are wrong with "
        "doing so. First, a password has far less randomness than a key of the "
        "same length, so an attacker searches the space of likely passwords "
        "rather than the space of possible keys. Second, if the same password "
        "is used for two files, both are encrypted under the same key.", styles)]
    story += [P(
        "CipherKeep therefore runs key (k) through a deliberately slow "
        "key-derivation function together with a random per-file salt, which "
        "answers both problems: guessing costs real CPU time, and the same "
        "password produces a different key for every file.", styles)]
    story += diagram_kdf(styles)

    story += [P(
        "The 64 bytes of output are split into two independent keys. Using one "
        "key for both confidentiality and integrity is a classic construction "
        "error — it allows interactions between the two algorithms that are "
        "hard to reason about. Keeping them separate removes the question "
        "entirely.", styles)]

    story += [code("""
def split_key(master: bytes) -> tuple[bytes, bytes]:
    \"\"\"Split derived material into (encryption_key, mac_key).\"\"\"
    if len(master) < ENC_KEY_LEN + MAC_KEY_LEN:
        raise ValueError("key material is too short to split")
    return master[:ENC_KEY_LEN], master[ENC_KEY_LEN:ENC_KEY_LEN + MAC_KEY_LEN]
""", styles)]

    story += [P("4.2&nbsp;&nbsp;The three ciphers", styles, "H2")]
    story += [table([
        ["Engine", "Construction", "Purpose"],
        ["<font name='Mono' size='8'>aes-256-gcm</font>",
         "AES in Galois/Counter Mode. Authenticated encryption: the library "
         "appends a 16-byte tag that must verify before any plaintext is "
         "released.",
         "<b>Real data.</b> The default, and the only one to use."],
        ["<font name='Mono' size='8'>custom-sha256-ctr</font>",
         "SHA-256 in counter mode as a keystream, XORed with the padded "
         "plaintext, then a columnar transposition keyed by the key. Integrity "
         "from a separate HMAC-SHA256 tag.",
         "Satisfies the part of the brief that permits a custom algorithm; "
         "demonstrates how the primitives compose."],
        ["<font name='Mono' size='8'>hybrid</font>",
         "The custom cipher applied to the plaintext first, then AES-256-GCM "
         "over the result, under a different key.",
         "Defence in depth. An attacker holding one key alone learns nothing."],
    ], styles, [36 * mm, 76 * mm, 58 * mm])]

    story += [P(
        "It should be stated plainly: <b>the custom cipher alone is not as "
        "strong as AES.</b> Its keystream is built from a hash rather than a "
        "purpose-designed permutation, and it has not been analysed by anyone. "
        "It exists because the brief invites a custom algorithm and because "
        "building one is instructive. AES-256-GCM remains the correct choice "
        "for anything that matters.", styles)]

    story += [P("4.3&nbsp;&nbsp;The .ck container", styles, "H2")]
    story += diagram_container(styles)
    story += [P(
        "The header is written as plain JSON so that it can be read without the "
        "key, which is what allows the interface to show a container's "
        "metadata before the user supplies one. It is, however, passed to the "
        "cipher as <b>associated data</b>.", styles)]
    story += [P(
        "Associated data is authenticated but not encrypted. The effect is "
        "that the header cannot be modified without detection, while remaining "
        "readable. If an attacker changes the algorithm name, the salt, the "
        "recorded file name or the nonce, the authentication check fails and "
        "decryption stops rather than silently producing nonsense.", styles)]
    story += [P(
        "This is the mechanism behind the brief's central requirement. A tool "
        "that knows the key still cannot open the file unless it also "
        "reproduces this layout and produces a header whose tag matches.", styles)]

    story += [code("""
# container.py -- the header becomes the associated data

header = _make_header(algorithm=algorithm, kdf=kdf, params=params,
                      salt=salt, nonce=nonce,
                      filename=filename, size=len(plaintext))
raw_header = _serialise(header)

ciphertext = ciphers.encrypt(
    algorithm,
    KeySet(encryption_key, mac_key),
    nonce,
    plaintext,
    aad=raw_header,          # <- authenticated, not encrypted
)
return MAGIC + _LEN.pack(len(raw_header)) + raw_header + ciphertext
""", styles)]

    story += [P("4.4&nbsp;&nbsp;Detecting a wrong key or a damaged file", styles, "H2")]
    story += [P(
        "Both cases raise the same <font name='Mono' size='8.5'>WrongKeyError</font>. "
        "This is a deliberate choice rather than an oversight. Distinguishing "
        "“the key was wrong” from “the file was corrupted” hands "
        "an attacker a useful signal: it confirms that a guessed key produced a "
        "structurally valid result, which is a step towards finding the right "
        "one. Reporting a single failure tells them nothing.", styles)]
    story += [P(
        "Tag comparisons use <font name='Mono' size='8.5'>hmac.compare_digest</font>, "
        "which takes the same time regardless of where two byte strings first "
        "differ. A naive <font name='Mono' size='8.5'>==</font> would leak the "
        "length of the matching prefix through timing.", styles)]

    # =====================================================================
    story += [P("5&nbsp;&nbsp;Implementation", styles, "H1")]

    story += [P("5.1&nbsp;&nbsp;The custom cipher", styles, "H2")]
    story += [P(
        "The custom engine is built from three pieces, each of which is easy to "
        "state and to check.", styles)]
    story += [P(
        "<b>Keystream.</b> SHA-256 is evaluated over the key, the nonce and a "
        "counter that increments until enough bytes have been produced. This is "
        "the same structure as a real stream cipher, with a hash standing in "
        "for the permutation.", styles)]
    story += [code("""
def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(key + nonce + struct.pack(">Q", counter)).digest()
        counter += 1
    return bytes(out[:length])
""", styles)]
    story += [P(
        "<b>Columnar transposition.</b> The key is hashed to produce one byte "
        "per column; sorting the column indices by those bytes yields a "
        "permutation that only somebody holding the key can reproduce. The "
        "data is written in row by row and read out column by column, in that "
        "permutation order. This step destroys the byte positions that a plain "
        "XOR keystream would preserve.", styles)]
    story += [P(
        "<b>Composition.</b> The plaintext is padded to a multiple of the "
        "block width, XORed with the keystream, then transposed.", styles)]
    story += [code("""
def custom_encrypt(key: bytes, nonce: bytes, plaintext: bytes) -> bytes:
    padded = _pkcs7_pad(plaintext)
    stream = _keystream(key, nonce, len(padded))
    shuffled = _transpose(_xor(padded, stream), BLOCK, _column_order(key, BLOCK))
    return shuffled
""", styles)]
    story += [P(
        "Decryption reverses the three steps exactly: untranspose, XOR with the "
        "same keystream, remove the padding. If the key is wrong the padding "
        "will almost never be well formed, which is a second line of defence "
        "behind the HMAC tag.", styles)]

    story += [P("5.2&nbsp;&nbsp;File handling", styles, "H2")]
    story += [P(
        "Files are read as raw bytes and treated as opaque. Nothing in the "
        "engine inspects a file's type, which is what makes the same code work "
        "for an image, a PDF, a zip archive and a compiled binary without any "
        "special cases.", styles)]
    story += [P(
        "The original file name and size are recorded in the header, so "
        "decryption can restore the original name rather than leaving the user "
        "with <font name='Mono' size='8.5'>document.pdf.ck</font>. The "
        "trade-off is that the name is not secret; only the contents are. This "
        "is recorded in section 9.", styles)]
    story += [P(
        "Encryption reads the whole file into memory. For a course project "
        "dealing with documents and images this is acceptable and keeps the "
        "code short; it is listed as a limitation in section 9. Hashing, which "
        "is expected to meet much larger inputs, streams in 1 MiB blocks.", styles)]

    story += [P("5.3&nbsp;&nbsp;The hashing feature", styles, "H2")]
    story += [P(
        "The brief asks for hashing as a separate feature, and it is separate "
        "at every level: its own module, its own tab, and no shared code with "
        "the encryption path. This reflects a real distinction — hashing is "
        "one-way and (for a plain digest) unkeyed, so it cannot be used to "
        "recover anything.", styles)]
    story += [P("The tab offers three things:", styles)]
    story += bullets([
        "<b>Plain digests</b> of text or of a file, across ten algorithms: "
        "MD5 and SHA-1 for comparison, SHA-224/256/384/512, SHA3-256/512, and "
        "BLAKE2b/2s. A short note under the selector explains each, and the two "
        "broken ones are flagged as such.",
        "<b>Keyed digests (HMAC)</b>, which prove authenticity as well as "
        "integrity: only somebody holding the key could have produced the tag.",
        "<b>Password storage</b>, which hashes a password with PBKDF2-HMAC-"
        "SHA-256 at 600,000 iterations and stores it as a self-describing "
        "record, then verifies a candidate against it.",
    ], styles)
    story += [code("""
pbkdf2_sha256$600000$b1DxnvH1Ic8k3lNuraqGWQ==$vn6eepccfnB9UiCjC7PGAsUSNViGW3oAVuP3pvk+nG8=
     ^         ^              ^                                    ^
  scheme  iterations        salt                                hash
""", styles)]
    story += [P(
        "Storing the parameters alongside the hash means the cost can be raised "
        "later without invalidating existing records: an old record still "
        "carries the iteration count it was created with.", styles)]

    story += [P("5.4&nbsp;&nbsp;The interface", styles, "H2")]
    story += [P(
        "The interface uses tkinter, which ships with Python and needs no "
        "installation. It is not the most modern toolkit, but it keeps the "
        "dependency list to a single package for the cryptography and nothing "
        "else.", styles)]
    story += [P(
        "One implementation detail is worth recording because it was found the "
        "hard way. Windows was treating the process as <i>DPI unaware</i>: it "
        "reported a 1920×1080 display as 1280×720 and stretched the "
        "rendered image by 150% to fill the panel. The result was soft text and "
        "a window sized against numbers that were wrong by a factor of 1.5. "
        "<font name='Mono' size='8.5'>ui/dpi.py</font> now declares the process "
        "aware before any window is created. A test asserts both the awareness "
        "flag and that the screen size reported to tkinter matches the real "
        "display mode.", styles)]

    # =====================================================================
    story += [P("6&nbsp;&nbsp;Security Analysis", styles, "H1")]

    story += [P("6.1&nbsp;&nbsp;What is being protected, and from whom", styles, "H2")]
    story += [P(
        "The threat model is deliberately narrow, and stating it makes the "
        "boundaries of the design clear.", styles)]
    story += [P("<b>In scope.</b>", styles)]
    story += bullets([
        "An attacker who obtains the encrypted file. They must not be able to "
        "read the contents, and must not be able to alter it undetected.",
        "An attacker who obtains the file and <i>guesses</i> keys. Each guess "
        "must be expensive to test.",
        "An attacker who knows the file format and has the correct key. They "
        "still must not be able to open the file without reimplementing this "
        "application's construction exactly.",
    ], styles)
    story += [P("<b>Out of scope.</b>", styles)]
    story += bullets([
        "An attacker who can read the memory of the running process while the "
        "key is in it. Python gives no practical defence against this.",
        "An attacker who has installed a keylogger on the machine.",
        "A user who chooses a guessable key. The application raises the cost of "
        "each guess but cannot make a weak key strong.",
    ], styles)

    story += [P("6.2&nbsp;&nbsp;Attacks considered, and the response", styles, "H2")]
    story += [table([
        ["Attack", "Response"],
        ["<b>Brute force</b> over the key space",
         "scrypt at n=2<super>15</super>, r=8 makes each guess cost ~80 ms and "
         "32 MiB. A few million guesses becomes years of work."],
        ["<b>Dictionary and rainbow tables</b>",
         "A 32-byte random salt per file. Any precomputed table is useless "
         "because it would have to be rebuilt for every salt."],
        ["<b>Ciphertext tampering</b>",
         "AES-GCM's authentication tag, or an HMAC-SHA256 tag for the custom "
         "cipher. One flipped bit anywhere is detected."],
        ["<b>Header forgery</b> (changing the algorithm, the salt, the recorded "
         "file name)",
         "The header is associated data, so any edit changes what the tag "
         "covers and the check fails."],
        ["<b>Cutting and pasting</b> between files",
         "The nonce and salt are inside the authenticated header, so a body "
         "cannot be moved to a different header."],
        ["<b>Timing analysis</b> of the tag comparison",
         "<font name='Mono' size='8'>hmac.compare_digest</font> is used "
         "throughout; comparisons do not short-circuit on the first difference."],
        ["<b>Using one key for two purposes</b>",
         "The derived material is split into an encryption key and a MAC key, "
         "so the two roles never share a key."],
        ["<b>Deterministic output</b> (two files revealing that they are "
         "identical)",
         "A fresh salt and nonce per operation, so encrypting the same file "
         "twice produces unrelated output. Asserted by a test."],
        ["<b>Nonce reuse</b>, which is catastrophic for GCM",
         "The nonce is random and the key is new for every file, so a repeat "
         "is not a practical concern at this scale."],
    ], styles, [58 * mm, 112 * mm])]

    story += [P(
        "The brief for the alternative project option lists SQL injection, XSS "
        "and CSRF. Those are attacks on a networked application with a database "
        "and a browser session; CipherKeep has neither, so they do not apply "
        "here. Excluded by design rather than by omission.", styles)]

    story += [P("6.3&nbsp;&nbsp;Honest limitations", styles, "H2")]
    story += [P(
        "The following are genuine weaknesses, listed so that they are not "
        "mistaken for oversights.", styles)]
    story += [table([
        ["Limitation", "Consequence"],
        ["The custom cipher is not production-grade",
         "Its keystream comes from a hash rather than a designed permutation "
         "and has had no cryptanalysis. Use AES-256-GCM."],
        ["Keys are not protected in memory",
         "Python strings and bytes are ordinary heap objects. A memory dump "
         "while the application runs could recover the key."],
        ["The file name is not encrypted",
         "Anyone holding a container can read the original file name and size. "
         "Only the contents are protected."],
        ["Files are read whole into memory",
         "Encrypting a file several times larger than available RAM will fail. "
         "Hashing streams; encryption does not."],
        ["Key distribution is out of scope",
         "Both sides must already share key (k). There is no public-key mode and "
         "no safe channel for sending it."],
        ["Cost parameters are fixed defaults",
         "They can be raised in code and old files keep working, but the user "
         "cannot choose a level from the interface."],
    ], styles, [62 * mm, 108 * mm])]

    # =====================================================================
    story += [P("7&nbsp;&nbsp;Testing", styles, "H1")]

    story += [P("7.1&nbsp;&nbsp;Approach", styles, "H2")]
    story += [P(
        "There are two suites, and they test different things. The engine suite "
        "checks that the cryptography is correct against known answers and "
        "against adversarial input. The interface suite builds the real window "
        "and drives the real buttons, because a layout bug cannot be found by "
        "testing a function.", styles)]

    story += [table([
        ["Suite", "Tests", "Scope"],
        ["<font name='Mono' size='8'>tests/test_core.py</font>", "20",
         "The engine, with no window. Known-answer vectors where they exist."],
        ["<font name='Mono' size='8'>tests/smoke_gui.py</font>", "22",
         "The real window, driven through its real controls."],
    ], styles, [58 * mm, 16 * mm, 96 * mm])]

    story += [P("7.2&nbsp;&nbsp;What the engine tests establish", styles, "H2")]
    story += bullets([
        "A round trip for <b>every</b> cipher over six input shapes: empty, a "
        "single byte, ordinary text, 4096 bytes, all 256 byte values, and "
        "multi-byte UTF-8 including Bengali characters and an emoji.",
        "A round trip for <b>every</b> key-derivation function.",
        "A wrong key is rejected — for every cipher separately.",
        "Flipping <b>one bit</b> of the cipher text is detected — for every "
        "cipher separately.",
        "Editing one byte of the <b>header</b> is detected.",
        "Garbage input and a truncated file are rejected cleanly, not crashed on.",
        "A 200 kB binary file round trips byte for byte, and the container is "
        "larger than the original.",
        "A failed decryption writes <b>no</b> output file at all.",
        "The same input encrypts differently every time.",
        "Known answers: SHA-256, MD5 and SHA-1 of \"abc\"; HMAC-SHA256 from "
        "RFC 4231 test case 2.",
        "Password records are salted uniquely, verify correctly, and reject "
        "malformed input without raising.",
    ], styles)

    story += [P("7.3&nbsp;&nbsp;What the interface tests establish", styles, "H2")]
    story += bullets([
        "Encrypting and decrypting through the Text tab returns the original "
        "text, including non-ASCII characters.",
        "A wrong key produces a refusal, not a crash.",
        "A file round trips through the Files tab byte for byte.",
        "The header can be read without a key.",
        "A known SHA-256 vector is produced through the Hash tab.",
        "Password hashing and checking behave correctly, including the negative "
        "case.",
        "The window's bottom edge clears the taskbar and its right edge is on "
        "screen.",
        "The process is DPI aware, and the screen size reported to tkinter "
        "matches the real display mode.",
        "No widget on any tab overflows its parent — the failure mode that "
        "clips content silently.",
    ], styles)

    story += [P("7.4&nbsp;&nbsp;Defects found and fixed during development", styles, "H2")]
    story += [P(
        "These are recorded because they show where the design was wrong rather "
        "than merely incomplete, and because each one is now covered by a test.", styles)]
    story += [table([
        ["Defect", "Cause", "Fix"],
        ["The call to <font name='Mono' size='7.6'>Scrypt(maxmem=...)</font> "
         "raised a <font name='Mono' size='7.6'>TypeError</font>",
         "The parameter was removed in cryptography 48; the library no longer "
         "imposes a memory ceiling",
         "Removed the argument. Measured the cost at each setting and kept "
         "n=2<super>15</super>."],
        ["The bottom of the window was hidden behind the taskbar",
         "Sizing from <font name='Mono' size='7.6'>winfo_screenheight()</font>, "
         "which includes the taskbar",
         "Query the real work area from Windows and subtract the window "
         "decorations, measured by parking the window and reading back its "
         "origin."],
        ["The whole interface was blurred",
         "Windows treated the process as DPI unaware on a 150% display and "
         "stretched the rendered image",
         "<font name='Mono' size='7.6'>ui/dpi.py</font> declares the process "
         "aware before any window exists."],
        ["base64 ran off the right edge of the result box",
         "<font name='Mono' size='7.6'>wrap=\"word\"</font>, and base64 has no "
         "spaces, so a line was one unbreakable word",
         "Switched to <font name='Mono' size='7.6'>wrap=\"char\"</font>."],
        ["A tab was clipped, with no scrollbar and no warning",
         "The content needed more height than the tab was given",
         "Restructured the Hash tab to place two sections side by side; added "
         "an overflow walk to the interface tests."],
        ["The progress bar looked half-finished when idle",
         "An indeterminate bar draws a starting block even at value 0",
         "Construct it determinate and empty; switch mode only while working."],
        ["One test passed for the wrong reason",
         "It asserted that a file did not exist, but the path held the original "
         "file, which of course existed",
         "Corrected the test to use a path that cannot pre-exist."],
    ], styles, [44 * mm, 60 * mm, 66 * mm])]

    # =====================================================================
    story += [PageBreak()]
    story += [P("8&nbsp;&nbsp;The Interface", styles, "H1")]
    story += [P(
        "The three tabs as they appear at 1920×1080. The window sizes itself "
        "to the desktop work area, so the same layout holds on a smaller screen "
        "without any part of it being clipped.", styles)]

    story += figure("tab-text.png",
                    "Figure 4 — The Text tab. A message is encrypted to base64 "
                    "of a complete container; the status bar reports the algorithm "
                    "and the cipher text length.", styles)

    story += figure("tab-files.png",
                    "Figure 5 — The Files tab, showing the header of a container "
                    "read without a key. The cipher, the key-derivation parameters, "
                    "the original name and size are all visible, and all are "
                    "authenticated.", styles)

    story += [PageBreak()]
    story += figure("tab-hash.png",
                    "Figure 6 — The Hash tab. A known SHA-256 vector for \"abc\" "
                    "is shown next to the password-storage record, which carries its "
                    "own scheme, iteration count and salt.", styles)

    # =====================================================================
    story += [P("9&nbsp;&nbsp;Limitations and Future Work", styles, "H1")]

    story += [P(
        "The limitations listed in section 6.3 suggest where the project would "
        "go next. In rough order of value:", styles)]
    story += bullets([
        "<b>Streaming encryption.</b> Encrypting in blocks with a separate "
        "nonce per block would remove the memory ceiling and allow files of any "
        "size, at the cost of a more involved format and a decision about how "
        "to authenticate the sequence of blocks.",
        "<b>A passphrase strength meter.</b> The application currently accepts "
        "any non-empty key. Estimating the search space as the user types would "
        "discourage weak choices, which is the weakest link in the whole design.",
        "<b>Public-key mode.</b> A hybrid scheme — encrypt a random "
        "symmetric key with RSA or X25519 — would remove the need to share "
        "key (k) in advance, which is currently out of scope and the main "
        "practical obstacle to using the program for real.",
        "<b>Memory hardening.</b> Holding keys in a locked, non-swappable "
        "region and zeroing them after use would narrow the window in which a "
        "memory dump is useful. Python limits how far this can be taken.",
        "<b>Encrypting the header.</b> Storing the file name in encrypted form "
        "would leak less metadata, at the cost of the header no longer being "
        "readable without the key.",
        "<b>Packaging.</b> A single-file executable would remove the "
        "requirement to have Python installed.",
    ], styles)

    # =====================================================================
    story += [P("10&nbsp;&nbsp;Conclusion", styles, "H1")]
    story += [P(
        "CipherKeep meets the brief. It encrypts text and files of any format, "
        "decrypts them only with the correct key, and provides hashing as a "
        "genuinely separate feature. The requirement that no other application "
        "can open its output is satisfied structurally rather than by "
        "assumption: the container is private and its header is authenticated, "
        "so a correct key is necessary but not sufficient to read a file.", styles)]
    story += [P(
        "The parts of the design worth defending are the small ones. A password "
        "is never used as a key, and never for two purposes at once. Every file "
        "gets its own salt and nonce, so nothing is deterministic. A wrong key "
        "and a corrupted file are reported identically, so a failure teaches an "
        "attacker nothing. Where the implementation is weaker than it could be "
        "— the custom cipher, the in-memory keys, the readable file name "
        "— that is stated plainly rather than glossed over.", styles)]
    story += [P(
        "The exercise also made clear how much of applied cryptography is not "
        "the algorithm. None of the seven defects found during development was "
        "in the cipher; they were in the things around it — how a file is "
        "framed, how a window is measured, how a line of base64 is wrapped. "
        "Getting the primitives right is necessary, and it is the smaller half "
        "of the work.", styles)]

    story += [Spacer(1, 8 * mm)]
    story += [P("References", styles, "H1")]
    story += bullets([
        "NIST FIPS 197, <i>Advanced Encryption Standard</i>, 2001.",
        "NIST SP 800-38D, <i>Recommendation for Block Cipher Modes of "
        "Operation: GCM and GMAC</i>, 2007.",
        "NIST FIPS 180-4, <i>Secure Hash Standard</i>, 2015.",
        "NIST FIPS 202, <i>SHA-3 Standard</i>, 2015.",
        "Internet RFC 4231, <i>Identifiers and Test Vectors for HMAC-SHA-2</i>, "
        "2005 — the source of the HMAC test vector used in section 7.2.",
        "Internet RFC 8018, <i>PKCS #5: Password-Based Cryptography "
        "Specification</i>, 2017.",
        "C. Percival and S. Josefsson, <i>The scrypt Password-Based Key "
        "Derivation Function</i>, RFC 7914, 2016.",
        "OWASP Password Storage Cheat Sheet — the source of the 600,000 "
        "iteration recommendation for PBKDF2-HMAC-SHA256.",
        "Python documentation: <font name='Mono' size='8'>cryptography</font>, "
        "<font name='Mono' size='8'>hashlib</font>, <font name='Mono' size='8'>"
        "hmac</font>, <font name='Mono' size='8'>tkinter</font>.",
    ], styles)

    return story


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main() -> int:
    register_fonts()
    styles = build_styles()

    document = ReportTemplate(
        str(OUTPUT),
        title="CipherKeep — Project Report",
        author="CipherKeep",
        subject="Secure text and file encryption",
    )
    # multiBuild, not build: the table of contents needs a second pass to
    # learn the page numbers of the headings it lists.
    document.multiBuild(build_story(styles))

    size = OUTPUT.stat().st_size
    print(f"wrote {OUTPUT}")
    print(f"      {document.page} pages, {size / 1024:.0f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
