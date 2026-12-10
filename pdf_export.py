import re
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

_REPLACE = {
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2022": "-", "\u2026": "...",
    "\u00a0": " ",
}


def _clean(text: str) -> str:
    for k, v in _REPLACE.items():
        text = text.replace(k, v)
    # built-in PDF fonts sirf latin-1 support karte hain
    return text.encode("latin-1", "replace").decode("latin-1")


def _inline(text: str) -> str:
    text = escape(_clean(text))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", text)
    return text


def markdown_to_pdf(markdown_text: str, out_path: str, title: str = "Research Report") -> str:
    base = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=base["BodyText"], fontSize=10.5, leading=15, spaceAfter=6)
    url_style = ParagraphStyle("Url", parent=body, wordWrap="CJK", fontSize=9.5)
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=18, bulletIndent=6)
    h1 = ParagraphStyle("H1", parent=base["Heading1"], fontSize=20, spaceAfter=12)
    h2 = ParagraphStyle("H2", parent=base["Heading2"], fontSize=15, spaceBefore=10, spaceAfter=6)
    h3 = ParagraphStyle("H3", parent=base["Heading3"], fontSize=12.5, spaceBefore=8, spaceAfter=4)

    doc = SimpleDocTemplate(
        out_path, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title=_clean(title),
    )

    story = []
    for raw in markdown_text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            story.append(Spacer(1, 4))
        elif line.startswith("### "):
            story.append(Paragraph(_inline(line[4:]), h3))
        elif line.startswith("## "):
            story.append(Paragraph(_inline(line[3:]), h2))
        elif line.startswith("# "):
            story.append(Paragraph(_inline(line[2:]), h1))
        elif re.match(r"^\s*[-*]\s+", line):
            content = re.sub(r"^\s*[-*]\s+", "", line)
            style = ParagraphStyle("BU", parent=bullet, wordWrap="CJK") if "http" in content else bullet
            story.append(Paragraph(_inline(content), style, bulletText="-"))
        else:
            story.append(Paragraph(_inline(line), url_style if "http" in line else body))

    doc.build(story)
    return out_path
