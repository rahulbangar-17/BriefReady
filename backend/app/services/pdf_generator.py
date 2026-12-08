import os
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def generate_pdf(brief, deliverables):

    # 1. Set paths
    BASE_DIR = Path(__file__).resolve().parents[2]
    FONT_DIR = BASE_DIR / "fonts"

    regular_font = FONT_DIR / "DejaVuSans.ttf"
    bold_font = FONT_DIR / "DejaVuSans-Bold.ttf"

    if not regular_font.exists() or not bold_font.exists():
        raise FileNotFoundError(
            "DejaVuSans.ttf and DejaVuSans-Bold.ttf "
            "must be placed inside the backend/fonts folder."
        )

    # 2. Register Unicode fonts
    if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("DejaVu", str(regular_font))
        )

    if "DejaVu-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont("DejaVu-Bold", str(bold_font))
        )

    pdfmetrics.registerFontFamily(
        "DejaVu",
        normal="DejaVu",
        bold="DejaVu-Bold",
        italic="DejaVu",
        boldItalic="DejaVu-Bold"
    )

    # 3. Create output folder
    output_dir = BASE_DIR / "generated_pdfs"
    output_dir.mkdir(exist_ok=True)

    file_path = output_dir / "project_brief.pdf"

    document = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    # 4. Set styles
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontName="DejaVu-Bold",
        fontSize=18
    )

    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontName="DejaVu-Bold",
        fontSize=13
    )

    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["BodyText"],
        fontName="DejaVu",
        fontSize=9,
        leading=14
    )

    content = []

    # 5. Project title
    content.append(Paragraph(
        "BriefReady - Project Brief",
        title_style
    ))

    content.append(Spacer(1, 20))

    content.append(Paragraph(
        f"<b>Project Title:</b> {escape(str(brief['project_title']))}",
        body_style
    ))

    content.append(Spacer(1, 15))

    # 6. Project overview
    content.append(Paragraph(
        "Project Overview",
        heading_style
    ))

    content.append(Paragraph(
        escape(str(brief["project_overview"])),
        body_style
    ))

    content.append(Spacer(1, 15))

    # 7. Requirement sections
    sections = [
        ("Confirmed Requirements", brief["confirmed_requirements"]),
        ("Excluded Requirements", brief["excluded_requirements"]),
        ("Unclear Requirements", brief["unclear_requirements"])
    ]

    for title, items in sections:

        content.append(Paragraph(title, heading_style))

        if items:
            for item in items:

                text = escape(str(
                    item.get("requirement", item.get("phrase", ""))
                ))

                evidence = escape(str(item.get("evidence", "")))

                content.append(Paragraph(
                    f"• {text} | Evidence: {evidence}",
                    body_style
                ))

        else:
            content.append(Paragraph(
                "None identified.",
                body_style
            ))

        content.append(Spacer(1, 10))

    # 8. Missing information
    content.append(Paragraph(
        "Missing Information",
        heading_style
    ))

    if brief["missing_information"]:

        for item in brief["missing_information"]:
            content.append(Paragraph(
                f"• {escape(str(item))}",
                body_style
            ))

    else:
        content.append(Paragraph(
            "No missing information detected.",
            body_style
        ))

    content.append(Spacer(1, 15))

    # 9. Project details
    content.append(Paragraph(
        "Project Details",
        heading_style
    ))

    details = brief["project_details"]

    table_data = [
        ["Field", "Value"],
        ["Budget", str(details["budget"] or "Not specified")],
        ["Deadline", str(details["deadline"] or "Not specified")],
        ["Pages", str(details["number_of_pages"] or "Not specified")],
        ["Design", str(details["design_preferences"] or "Not specified")],
        ["Target Audience", str(details["target_audience"] or "Not specified")]
    ]

    table_data = [
        [escape(str(cell)) for cell in row]
        for row in table_data
    ]

    table = Table(
        table_data,
        colWidths=[150, 300],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
        ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    content.append(table)

    content.append(Spacer(1, 20))

    # 10. Deliverables checklist
    content.append(Paragraph(
        "Deliverables Checklist",
        heading_style
    ))

    for item in deliverables["deliverables"]:

        name = escape(str(item["deliverable"]))
        status = escape(str(item["status"]))

        content.append(Paragraph(
            f"[ ] {name} - {status}",
            body_style
        ))

    # 11. Generate PDF
    document.build(content)

    return str(file_path)