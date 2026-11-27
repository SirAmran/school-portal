import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from results.models import ClassAverage, Result

NAVY = colors.HexColor("#0b1f3a")
GOLD = colors.HexColor("#c9a24b")

styles = getSampleStyleSheet()
title_style = ParagraphStyle("SchoolTitle", parent=styles["Title"], textColor=NAVY, fontSize=16)
subtitle_style = ParagraphStyle("SchoolSubtitle", parent=styles["Normal"], textColor=colors.grey, fontSize=9, spaceAfter=10)
h2_style = ParagraphStyle("SectionHeading", parent=styles["Heading2"], textColor=NAVY, fontSize=11, spaceBefore=12, spaceAfter=6)
normal_style = styles["Normal"]


def _image_source(field):
    """Read a FieldFile into memory so this works with local or S3 storage."""
    field.open("rb")
    try:
        return io.BytesIO(field.read())
    finally:
        field.close()


def _header(student, subtitle_text):
    """School name/logo block + student photo, shared by report card and transcript."""
    elements = []

    photo = None
    photo_field = getattr(student.user, "profile_photo", None)
    if photo_field:
        try:
            photo = Image(_image_source(photo_field), width=25 * mm, height=30 * mm)
        except Exception:
            photo = None

    title_block = [
        Paragraph("SECONDARY SCHOOL", title_style),
        Paragraph(subtitle_text, subtitle_style),
    ]
    if photo:
        header_table = Table([[title_block, photo]], colWidths=[130 * mm, 30 * mm])
        header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elements.append(header_table)
    else:
        elements.extend(title_block)

    divider = Table([[""]], colWidths=[170 * mm], rowHeights=[1.2])
    divider.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GOLD)]))
    elements.append(divider)
    elements.append(Spacer(1, 8))
    return elements


def _student_info_table(student, extra_rows=None):
    rows = [
        ["Name:", student.user.get_full_name(), "Admission No.:", student.admission_number],
        ["Class:", str(student.current_class or "-"), "Session:", str(student.current_session or "-")],
    ]
    if extra_rows:
        rows.extend(extra_rows)
    table = Table(rows, colWidths=[25 * mm, 60 * mm, 25 * mm, 60 * mm])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def build_report_card_pdf(student, term):
    """
    One term's report card: subject-by-subject scores, average, overall
    class position, and teacher/principal remarks - matching the spec's
    report card field list exactly.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=18 * mm, bottomMargin=18 * mm,
                             leftMargin=20 * mm, rightMargin=20 * mm)
    elements = []

    elements.extend(_header(student, "STUDENT REPORT CARD"))
    elements.append(_student_info_table(student, extra_rows=[["Term:", str(term), "Session:", str(term.session)]]))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("Subject Results", h2_style))
    results = (
        Result.objects.filter(student=student, term=term, status=Result.ResultStatus.APPROVED)
        .select_related("subject").order_by("subject__name")
    )
    data = [["Subject", "CA (20)", "Test (20)", "Exam (60)", "Total (100)", "Grade", "Position", "Remark"]]
    for r in results:
        data.append([
            r.subject.name, str(r.ca_score), str(r.test_score), str(r.exam_score),
            str(r.total_score), r.grade, str(r.position or "-"), r.remark,
        ])
    if len(data) == 1:
        data.append(["No approved results for this term yet.", "", "", "", "", "", "", ""])

    table = Table(data, colWidths=[35 * mm, 18 * mm, 18 * mm, 18 * mm, 20 * mm, 15 * mm, 18 * mm, 28 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 10))

    class_average = ClassAverage.objects.filter(student=student, term=term).first()
    average_score = class_average.average_score if class_average else "-"
    overall_position = class_average.overall_position if class_average else "-"

    summary = Table([
        ["Average Score", average_score, "Overall Position", overall_position],
    ], colWidths=[35 * mm, 40 * mm, 35 * mm, 40 * mm])
    summary.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    elements.append(summary)
    elements.append(Spacer(1, 14))

    teacher_remark = next((r.teacher_remark for r in results if r.teacher_remark), "")
    principal_remark = next((r.principal_remark for r in results if r.principal_remark), "")
    elements.append(Paragraph("Teacher's Remark", h2_style))
    elements.append(Paragraph(teacher_remark or "—", normal_style))
    elements.append(Paragraph("Principal's Remark", h2_style))
    elements.append(Paragraph(principal_remark or "—", normal_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


def build_transcript_pdf(student):
    """
    Full academic transcript: every session and term the student has
    approved results for, with subject scores and an overall performance
    summary line per term.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=18 * mm, bottomMargin=18 * mm,
                             leftMargin=20 * mm, rightMargin=20 * mm)
    elements = []

    elements.extend(_header(student, "ACADEMIC TRANSCRIPT"))
    elements.append(_student_info_table(student))
    elements.append(Spacer(1, 10))

    results = (
        Result.objects.filter(student=student, status=Result.ResultStatus.APPROVED)
        .select_related("subject", "session", "term")
        .order_by("session__start_date", "term__start_date", "subject__name")
    )

    from collections import defaultdict
    grouped = defaultdict(list)
    for r in results:
        grouped[(r.session, r.term)].append(r)

    if not grouped:
        elements.append(Paragraph("No approved results are on record yet.", normal_style))

    for (session, term), term_results in sorted(grouped.items(), key=lambda kv: (kv[0][0].start_date, kv[0][1].start_date)):
        elements.append(Paragraph(f"{session} — {term}", h2_style))
        data = [["Subject", "Total (100)", "Grade", "Remark"]]
        for r in term_results:
            data.append([r.subject.name, str(r.total_score), r.grade, r.remark])
        table = Table(data, colWidths=[60 * mm, 30 * mm, 25 * mm, 55 * mm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]))
        elements.append(table)

        class_average = ClassAverage.objects.filter(student=student, session=session, term=term).first()
        if class_average:
            elements.append(Paragraph(
                f"Term average: <b>{class_average.average_score}</b> &nbsp;|&nbsp; "
                f"Overall class position: <b>{class_average.overall_position or '-'}</b>",
                normal_style
            ))
        elements.append(Spacer(1, 10))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
