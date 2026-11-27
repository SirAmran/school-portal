import io

from reportlab.lib.units import mm as mm_unit
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas


CARD_WIDTH = 85 * mm_unit   # standard ID-1 card size
CARD_HEIGHT = 54 * mm_unit

NAVY = HexColor("#0b1f3a")
GOLD = HexColor("#c9a24b")
WHITE = HexColor("#ffffff")


def _image_source(field):
    """Read a FieldFile into memory so this works with local or S3 storage."""
    field.open("rb")
    try:
        return io.BytesIO(field.read())
    finally:
        field.close()


def render_id_card_pdf(student, id_card):
    """
    Renders a single credit-card-sized student ID onto one PDF page.
    Returns raw PDF bytes, ready to be served as a download.
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(CARD_WIDTH, CARD_HEIGHT))

    # Header band
    c.setFillColor(NAVY)
    c.rect(0, CARD_HEIGHT - 14 * mm_unit, CARD_WIDTH, 14 * mm_unit, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(4 * mm_unit, CARD_HEIGHT - 6 * mm_unit, "SECONDARY SCHOOL")
    c.setFont("Helvetica", 6)
    c.drawString(4 * mm_unit, CARD_HEIGHT - 10 * mm_unit, "STUDENT IDENTITY CARD")

    # Gold accent line
    c.setFillColor(GOLD)
    c.rect(0, CARD_HEIGHT - 15 * mm_unit, CARD_WIDTH, 1 * mm_unit, fill=1, stroke=0)

    # Photo placeholder box
    photo_x, photo_y = 4 * mm_unit, 6 * mm_unit
    photo_w, photo_h = 20 * mm_unit, 24 * mm_unit
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.5)
    c.rect(photo_x, photo_y, photo_w, photo_h, fill=0, stroke=1)

    photo_field = getattr(student.user, "profile_photo", None)
    drew_photo = False
    if photo_field:
        try:
            c.drawImage(
                _image_source(photo_field), photo_x, photo_y,
                width=photo_w, height=photo_h,
                preserveAspectRatio=True, anchor="c", mask="auto",
            )
            drew_photo = True
        except Exception:
            drew_photo = False
    if not drew_photo:
        c.setFont("Helvetica", 5)
        c.setFillColor(NAVY)
        c.drawCentredString(photo_x + photo_w / 2, photo_y + photo_h / 2, "PHOTO")

    # Student details
    text_x = 26 * mm_unit
    text_y = CARD_HEIGHT - 19 * mm_unit
    c.setFillColor(NAVY)

    full_name = student.user.get_full_name() or student.user.username
    fields = [
        ("Name", full_name.upper()),
        ("Admission No.", student.admission_number),
        ("Class", str(student.current_class) if student.current_class else "-"),
        ("Session", str(student.current_session) if student.current_session else "-"),
    ]
    for label, value in fields:
        c.setFont("Helvetica", 5.5)
        c.drawString(text_x, text_y, label.upper())
        c.setFont("Helvetica-Bold", 7)
        c.drawString(text_x, text_y - 3.2 * mm_unit, value)
        text_y -= 7.2 * mm_unit

    # QR code (bottom-right)
    qr_size = 16 * mm_unit
    qr_x = CARD_WIDTH - qr_size - 4 * mm_unit
    qr_y = 4 * mm_unit
    if id_card.qr_code:
        try:
            c.drawImage(
                _image_source(id_card.qr_code), qr_x, qr_y,
                width=qr_size, height=qr_size,
            )
        except Exception:
            pass

    c.setFont("Helvetica", 5)
    c.setFillColor(NAVY)
    c.drawCentredString(qr_x + qr_size / 2, qr_y - 3, "Scan to verify")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()
