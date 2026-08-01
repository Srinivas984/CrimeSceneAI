from collections import Counter
from io import BytesIO
from statistics import mean
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _format_datetime(value):
    if value is None:
        return "N/A"

    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d %H:%M:%S")

    return str(value)


def _format_bytes(value):
    return f"{value:,} bytes"


def _cell_text(value):
    return Paragraph(escape(str(value)), body_style)


def _build_table(headers, rows, col_widths):
    table_data = [[_cell_text(header) for header in headers]]
    table_data.extend([[row[index] for index in range(len(row))] for row in rows])

    table = LongTable(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#20303a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LEADING", (0, 0), (-1, -1), 11),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#aab7c2")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7f9")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    return table


def _section_title(text):
    return Paragraph(escape(text), section_style)


def build_case_report_pdf(case_detail, investigation=None):
    if hasattr(case_detail, "case"):
        case = case_detail.case
        images = case_detail.images
        detections = case_detail.detections
        reconstruction = case_detail.reconstruction
    else:
        case = case_detail["case"]
        images = case_detail["images"]
        detections = case_detail["detections"]
        reconstruction = case_detail["reconstruction"]

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.72 * inch,
        rightMargin=0.72 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.8 * inch,
        title="Forensic Intelligence Platform",
        author="CrimeSceneAI",
    )

    elements = []

    elements.append(Spacer(1, 0.35 * inch))
    elements.append(Paragraph("Forensic Intelligence Platform", title_style))
    elements.append(Paragraph("Professional Forensic Report", subtitle_style))
    elements.append(Spacer(1, 0.22 * inch))

    case_rows = [
        [_cell_text("Case ID"), _cell_text(case.id)],
        [_cell_text("Title"), _cell_text(case.title)],
        [_cell_text("Description"), _cell_text(case.description or "N/A")],
        [_cell_text("Status"), _cell_text(case.status)],
        [_cell_text("Created Date"), _cell_text(_format_datetime(case.created_at))],
        [_cell_text("Image Count"), _cell_text(case.image_count)],
    ]
    elements.append(_section_title("Case Summary"))
    elements.append(Spacer(1, 0.08 * inch))
    elements.append(_build_table(["Field", "Value"], case_rows, [1.7 * inch, 4.9 * inch]))
    elements.append(Spacer(1, 0.2 * inch))

    detection_count = len(detections)
    average_confidence = mean([detection.confidence for detection in detections]) if detections else 0.0
    object_counts = Counter(detection.object_name for detection in detections)

    evidence_rows = [
        [_cell_text("Total detections"), _cell_text(detection_count)],
        [_cell_text("Average confidence"), _cell_text(f"{average_confidence:.1%}")],
    ]
    elements.append(_section_title("Evidence Summary"))
    elements.append(Spacer(1, 0.08 * inch))
    elements.append(_build_table(["Metric", "Value"], evidence_rows, [2.0 * inch, 4.6 * inch]))
    elements.append(Spacer(1, 0.14 * inch))

    counts_rows = [[_cell_text(object_name), _cell_text(count)] for object_name, count in sorted(object_counts.items(), key=lambda item: (-item[1], item[0]))]
    if not counts_rows:
        counts_rows = [[_cell_text("No detections recorded"), _cell_text("0")]]

    elements.append(_build_table(["Object Class", "Count"], counts_rows, [3.9 * inch, 2.7 * inch]))
    elements.append(Spacer(1, 0.2 * inch))

    image_rows = [[
        _cell_text(image.file_name),
        _cell_text(_format_bytes(image.file_size)),
        _cell_text(_format_datetime(image.uploaded_at)),
    ] for image in images]
    if not image_rows:
        image_rows = [[_cell_text("No images available"), _cell_text("N/A"), _cell_text("N/A")]]

    elements.append(_section_title("Image List"))
    elements.append(Spacer(1, 0.08 * inch))
    elements.append(_build_table(["File Name", "File Size", "Upload Time"], image_rows, [3.5 * inch, 1.2 * inch, 1.9 * inch]))
    elements.append(Spacer(1, 0.2 * inch))

    reconstruction_rows = [
        [_cell_text("Status"), _cell_text(reconstruction.status if reconstruction else "Pending")],
        [_cell_text("Point cloud path"), _cell_text((reconstruction.point_cloud_path or reconstruction.model_path) if reconstruction else "N/A")],
    ]
    elements.append(_section_title("Reconstruction"))
    elements.append(Spacer(1, 0.08 * inch))
    elements.append(_build_table(["Field", "Value"], reconstruction_rows, [1.7 * inch, 4.9 * inch]))
    elements.append(Spacer(1, 0.2 * inch))

    detection_rows = [[
        _cell_text(detection.object_name),
        _cell_text(f"{detection.confidence:.1%}"),
        _cell_text(detection.image_id),
    ] for detection in detections]
    if not detection_rows:
        detection_rows = [[_cell_text("No detections recorded"), _cell_text("N/A"), _cell_text("N/A")]]

    elements.append(_section_title("Detection Table"))
    elements.append(Spacer(1, 0.08 * inch))
    elements.append(_build_table(["Object", "Confidence", "Source Image"], detection_rows, [2.3 * inch, 1.1 * inch, 3.2 * inch]))

    if investigation:
        elements.append(Spacer(1, 0.22 * inch))
        elements.append(_section_title("AI Investigator Analysis (AI-Generated, Evidence-Grounded)"))
        elements.append(Paragraph("This section is AI-generated analysis and is separate from factual evidence records. Each statement cites stored evidence or relationship IDs.", body_style))
        elements.append(Spacer(1, 0.08 * inch))
        summary = investigation.get("scene_summary", {})
        summary_text = summary.get("text", "No AI summary recorded.") if isinstance(summary, dict) else str(summary)
        elements.append(_build_table(["AI Summary", "Confidence"], [[_cell_text(summary_text), _cell_text(f"{float(investigation.get('confidence', 0)):.1%}")]], [5.3 * inch, 1.3 * inch]))
        for title, key in [("Observations", "observations"), ("Possible Sequence", "possible_sequence"), ("Alternative Sequence", "alternative_sequence"), ("Evidence Gaps", "evidence_gaps"), ("Recommendations", "recommendations")]:
            statements = investigation.get(key, [])
            if not statements:
                continue
            elements.append(Spacer(1, 0.12 * inch))
            elements.append(_section_title(title))
            rows = []
            for statement in statements:
                evidence_ids = ", ".join(statement.get("evidence_ids", [])) or "Relationship evidence only"
                relationship_ids = ", ".join(statement.get("relationship_ids", [])) or "None"
                rows.append([_cell_text(statement.get("text", "")), _cell_text(evidence_ids), _cell_text(relationship_ids), _cell_text(f"{float(statement.get('confidence', 0)):.1%}")])
            elements.append(_build_table(["AI-generated statement", "Evidence IDs", "Relationship IDs", "Confidence"], rows, [2.75 * inch, 1.35 * inch, 1.35 * inch, 0.8 * inch]))

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#98a7b3"))
        canvas.setLineWidth(0.6)
        canvas.line(doc.leftMargin, 0.6 * inch, letter[0] - doc.rightMargin, 0.6 * inch)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#5b6670"))
        canvas.drawString(doc.leftMargin, 0.4 * inch, "Forensic Intelligence Platform")
        canvas.drawRightString(letter[0] - doc.rightMargin, 0.4 * inch, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    document.build(elements, onFirstPage=add_page_number, onLaterPages=add_page_number)

    return buffer.getvalue()


styles = getSampleStyleSheet()
title_style = ParagraphStyle(
    name="ReportTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=22,
    leading=26,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#162029"),
)

subtitle_style = ParagraphStyle(
    name="ReportSubtitle",
    parent=styles["Normal"],
    fontName="Helvetica",
    fontSize=10.5,
    leading=13,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#53616d"),
)

section_style = ParagraphStyle(
    name="ReportSection",
    parent=styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=12.5,
    leading=15,
    textColor=colors.HexColor("#1d2a33"),
    spaceAfter=4,
    alignment=TA_LEFT,
)

body_style = ParagraphStyle(
    name="ReportBody",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=9,
    leading=11,
    textColor=colors.HexColor("#1f2933"),
)
