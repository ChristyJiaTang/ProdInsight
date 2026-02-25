"""PDF report generator — produces a polished, professional product intelligence brief."""

import re
import textwrap
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether,
)
from reportlab.lib import colors

from config import OUTPUT_DIR


# --- Color palette ---
DARK_NAVY = HexColor("#1a1a2e")
ACCENT_BLUE = HexColor("#0f4c75")
LIGHT_BLUE = HexColor("#3282b8")
LIGHT_GRAY = HexColor("#f5f5f5")
MEDIUM_GRAY = HexColor("#666666")
DARK_GRAY = HexColor("#333333")
WHITE = HexColor("#ffffff")


def _build_styles() -> dict:
    """Create custom paragraph styles for the report."""
    base = getSampleStyleSheet()

    styles = {
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontSize=32,
            leading=38,
            textColor=DARK_NAVY,
            spaceAfter=8,
            fontName="Helvetica-Bold",
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["Normal"],
            fontSize=14,
            leading=18,
            textColor=MEDIUM_GRAY,
            spaceAfter=4,
            fontName="Helvetica",
        ),
        "cover_meta": ParagraphStyle(
            "CoverMeta",
            parent=base["Normal"],
            fontSize=10,
            leading=14,
            textColor=MEDIUM_GRAY,
            fontName="Helvetica",
        ),
        "section_heading": ParagraphStyle(
            "SectionHeading",
            parent=base["Heading1"],
            fontSize=18,
            leading=22,
            textColor=DARK_NAVY,
            spaceBefore=20,
            spaceAfter=10,
            fontName="Helvetica-Bold",
            borderWidth=0,
            borderPadding=0,
        ),
        "sub_heading": ParagraphStyle(
            "SubHeading",
            parent=base["Heading2"],
            fontSize=13,
            leading=16,
            textColor=ACCENT_BLUE,
            spaceBefore=12,
            spaceAfter=6,
            fontName="Helvetica-Bold",
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontSize=10.5,
            leading=15,
            textColor=DARK_GRAY,
            spaceAfter=8,
            fontName="Helvetica",
            alignment=TA_JUSTIFY,
        ),
        "quote": ParagraphStyle(
            "Quote",
            parent=base["Normal"],
            fontSize=10.5,
            leading=15,
            textColor=ACCENT_BLUE,
            spaceAfter=8,
            fontName="Helvetica-Oblique",
            leftIndent=20,
            rightIndent=20,
            borderWidth=0,
            borderPadding=0,
        ),
        "source_item": ParagraphStyle(
            "SourceItem",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11,
            textColor=MEDIUM_GRAY,
            spaceAfter=3,
            fontName="Helvetica",
        ),
        "footer": ParagraphStyle(
            "Footer",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            textColor=MEDIUM_GRAY,
            fontName="Helvetica",
            alignment=TA_CENTER,
        ),
    }
    return styles


def _add_header_footer(canvas, doc):
    """Draw header line and page number on each page."""
    canvas.saveState()

    # Header line
    canvas.setStrokeColor(LIGHT_BLUE)
    canvas.setLineWidth(0.5)
    canvas.line(
        doc.leftMargin,
        doc.height + doc.topMargin - 5,
        doc.width + doc.leftMargin,
        doc.height + doc.topMargin - 5,
    )

    # Footer
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MEDIUM_GRAY)
    canvas.drawString(
        doc.leftMargin,
        0.5 * inch,
        "ProdInsight — AI Product Intelligence Brief",
    )
    canvas.drawRightString(
        doc.width + doc.leftMargin,
        0.5 * inch,
        f"Page {doc.page}",
    )

    canvas.restoreState()


def _markdown_to_flowables(text: str, styles: dict) -> list:
    """Convert markdown-formatted analysis text to reportlab flowables."""
    flowables = []
    lines = text.split("\n")
    current_paragraph = []

    def flush_paragraph():
        if current_paragraph:
            raw = " ".join(current_paragraph).strip()
            if raw:
                # Convert markdown bold/italic to reportlab markup
                raw = re.sub(r"\*\*\*(.+?)\*\*\*", r"<b><i>\1</i></b>", raw)
                raw = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", raw)
                raw = re.sub(r"\*(.+?)\*", r"<i>\1</i>", raw)
                # Escape any remaining special chars
                raw = raw.replace("&", "&amp;")
                raw = raw.replace("<b>", "BOLDOPEN").replace("</b>", "BOLDCLOSE")
                raw = raw.replace("<i>", "ITALOPEN").replace("</i>", "ITALCLOSE")
                raw = raw.replace("<", "&lt;").replace(">", "&gt;")
                raw = raw.replace("BOLDOPEN", "<b>").replace("BOLDCLOSE", "</b>")
                raw = raw.replace("ITALOPEN", "<i>").replace("ITALCLOSE", "</i>")

                flowables.append(Paragraph(raw, styles["body"]))
            current_paragraph.clear()

    for line in lines:
        stripped = line.strip()

        # Section headings: ### or ##
        heading_match = re.match(r"^(#{1,3})\s+(?:\d+\.\s*)?(.+)", stripped)
        if heading_match:
            flush_paragraph()
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2).strip()
            # Remove markdown bold from headings
            heading_text = re.sub(r"\*\*(.+?)\*\*", r"\1", heading_text)

            if level <= 2:
                flowables.append(Spacer(1, 6))
                flowables.append(
                    HRFlowable(
                        width="100%",
                        thickness=0.5,
                        color=LIGHT_BLUE,
                        spaceAfter=4,
                    )
                )
                flowables.append(Paragraph(heading_text, styles["section_heading"]))
            else:
                flowables.append(Paragraph(heading_text, styles["sub_heading"]))
            continue

        # Numbered section headings without markdown: "1. EXECUTIVE SUMMARY"
        num_heading_match = re.match(r"^(\d+)\.\s+([A-Z][A-Z\s&/\-]+)$", stripped)
        if num_heading_match:
            flush_paragraph()
            heading_text = num_heading_match.group(2).strip()
            flowables.append(Spacer(1, 6))
            flowables.append(
                HRFlowable(
                    width="100%", thickness=0.5, color=LIGHT_BLUE, spaceAfter=4
                )
            )
            flowables.append(Paragraph(heading_text, styles["section_heading"]))
            continue

        # Block quotes (lines starting with >)
        if stripped.startswith(">"):
            flush_paragraph()
            quote_text = stripped.lstrip("> ").strip()
            if quote_text:
                quote_text = f'"{quote_text}"'
                flowables.append(Paragraph(quote_text, styles["quote"]))
            continue

        # Bullet points — convert to indented paragraph with bullet char
        bullet_match = re.match(r"^[-*]\s+(.+)", stripped)
        if bullet_match:
            flush_paragraph()
            bullet_text = bullet_match.group(1)
            bullet_text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", bullet_text)
            bullet_text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", bullet_text)
            bullet_style = ParagraphStyle(
                "Bullet",
                parent=styles["body"],
                leftIndent=20,
                bulletIndent=8,
                bulletFontName="Helvetica",
                bulletFontSize=10,
            )
            flowables.append(
                Paragraph(f"\u2022  {bullet_text}", bullet_style)
            )
            continue

        # Empty line = paragraph break
        if not stripped:
            flush_paragraph()
            continue

        # Regular text — accumulate into paragraph
        current_paragraph.append(stripped)

    flush_paragraph()
    return flowables


def generate_pdf(
    product_name: str,
    analysis: str,
    sources: list,
    output_path: Path = None,
) -> Path:
    """Generate a professional PDF report.

    Args:
        product_name: Name of the product analyzed
        analysis: The full analysis text (markdown-formatted)
        sources: List of Source objects used
        output_path: Optional custom output path

    Returns:
        Path to the generated PDF
    """
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = re.sub(r"[^\w\-]", "_", product_name.lower())
        output_path = OUTPUT_DIR / f"{safe_name}_report_{timestamp}.pdf"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    styles = _build_styles()

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.9 * inch,
        rightMargin=0.9 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.8 * inch,
    )

    story = []

    # === COVER PAGE ===
    story.append(Spacer(1, 1.5 * inch))
    story.append(Paragraph("PRODUCT INTELLIGENCE BRIEF", styles["cover_meta"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(product_name, styles["cover_title"]))
    story.append(Spacer(1, 8))
    story.append(
        HRFlowable(width="40%", thickness=2, color=LIGHT_BLUE, spaceAfter=12)
    )

    date_str = datetime.now().strftime("%B %d, %Y")
    story.append(Paragraph(f"Generated on {date_str}", styles["cover_subtitle"]))
    story.append(
        Paragraph(
            f"Based on {len(sources)} sources across web, YouTube, X, and Reddit",
            styles["cover_subtitle"],
        )
    )
    story.append(Spacer(1, 0.5 * inch))

    # Source summary table on cover
    source_counts = {}
    for s in sources:
        source_counts[s.source_type] = source_counts.get(s.source_type, 0) + 1

    if source_counts:
        summary_data = [["Source Type", "Count"]]
        type_labels = {
            "web": "Web Articles & Blogs",
            "youtube": "YouTube Videos & Podcasts",
            "twitter": "X/Twitter Posts",
            "reddit": "Reddit Discussions",
        }
        for stype, count in sorted(source_counts.items()):
            summary_data.append([type_labels.get(stype, stype), str(count)])

        source_table = Table(summary_data, colWidths=[3 * inch, 1 * inch])
        source_table.setStyle(
            TableStyle(
                [
                    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
                    ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
                    ("TEXTCOLOR", (0, 0), (-1, 0), ACCENT_BLUE),
                    ("TEXTCOLOR", (0, 1), (-1, -1), DARK_GRAY),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.5, LIGHT_BLUE),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ]
            )
        )
        story.append(source_table)

    story.append(PageBreak())

    # === MAIN ANALYSIS ===
    analysis_flowables = _markdown_to_flowables(analysis, styles)
    story.extend(analysis_flowables)

    # === SOURCE APPENDIX ===
    story.append(PageBreak())
    story.append(
        HRFlowable(width="100%", thickness=0.5, color=LIGHT_BLUE, spaceAfter=4)
    )
    story.append(Paragraph("SOURCE APPENDIX", styles["section_heading"]))
    story.append(Spacer(1, 8))

    for i, source in enumerate(sources, 1):
        source_text = f"<b>[{i}]</b> [{source.source_type.upper()}] {source.title}"
        if source.author:
            source_text += f" — {source.author}"
        if source.date:
            source_text += f" ({source.date})"
        # Make URL a clickable link
        url = source.url
        source_text += f'<br/><font color="#3282b8"><link href="{url}">{url}</link></font>'
        story.append(Paragraph(source_text, styles["source_item"]))

    # === BUILD ===
    print(f"  [PDF] Generating report: {output_path}")
    doc.build(story, onFirstPage=_add_header_footer, onLaterPages=_add_header_footer)
    print(f"  [PDF] Report saved ({output_path.stat().st_size // 1024} KB)")

    return output_path
