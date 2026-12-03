"""Render a certificate of completion as PDF bytes, in one of two styles.

PLACEHOLDER LAYOUTS. "modern" and "academic" are drawn here until the official
templates are supplied; replace the drawing code, keep the content fields, the
QR verification code and the wording about vendor endorsement.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

STYLES = ("modern", "academic")
ACCENT = (0.45, 0.0, 0.0)  # Red Bear red, #730000


@dataclass(frozen=True)
class CertificateData:
    certificate_id: str
    student_name: str
    course_title: str
    completed_on: str  # ISO date, e.g. 2026-12-03
    average_score: float
    verify_url: str
    style: str = "modern"


def _qr(c: canvas.Canvas, url: str, x: float, y: float, size: float) -> None:
    widget = QrCodeWidget(url)
    left, bottom, right, top = widget.getBounds()
    drawing = Drawing(size, size, transform=[size / (right - left), 0, 0, size / (top - bottom), 0, 0])
    drawing.add(widget)
    renderPDF.draw(drawing, c, x, y)


def render_certificate(data: CertificateData) -> bytes:
    """Wording follows the Red Bear AI Academy templates (Modern v1.0 and Academic v1.0).

    Layout and colours are still placeholders: the templates were read as text only.
    """
    if data.style not in STYLES:
        raise ValueError(f"unknown certificate style: {data.style}")
    buf = BytesIO()
    width, height = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(width, height))
    c.setStrokeColorRGB(*ACCENT)
    if data.style == "modern":
        c.setFillColorRGB(*ACCENT)
        c.rect(0, height - 24, width, 24, stroke=0, fill=1)
        title_font, body_font, name_font = "Helvetica-Bold", "Helvetica", "Helvetica-Bold"
        c.setLineWidth(2)
        c.rect(40, 40, width - 80, height - 80)
    else:  # academic
        title_font, body_font, name_font = "Times-Bold", "Times-Roman", "Times-BoldItalic"
        c.setLineWidth(6)
        c.rect(30, 30, width - 60, height - 60)
        c.setLineWidth(1)
        c.rect(44, 44, width - 88, height - 88)
    c.setFillColorRGB(0, 0, 0)
    c.setFont(title_font, 26)
    c.drawCentredString(width / 2, height - 105, "RED BEAR AI ACADEMY")
    c.setFont(body_font, 16)
    c.drawCentredString(width / 2, height - 150, "I hereby certify that")
    c.setFont(name_font, 28)
    c.drawCentredString(width / 2, height - 190, data.student_name)
    c.setFont(body_font, 16)
    c.drawCentredString(width / 2, height - 225, "was awarded the certificate of")
    c.setFont(name_font, 20)
    c.drawCentredString(width / 2, height - 255, data.course_title)
    c.setFont(body_font, 14)
    c.drawCentredString(width / 2, height - 285, f"on {_long_date(data.completed_on)}")
    c.setFont(body_font, 11)
    c.drawCentredString(width / 2, height - 310,
                        f"Average score {data.average_score:.1f}% across three full practice exams")
    # Signatures, as printed on the template
    c.setFont(name_font, 12)
    c.drawCentredString(width / 3, 150, "Cindy CM Haast")
    c.drawCentredString(2 * width / 3, 150, "Dan Oliver")
    c.setFont(body_font, 11)
    c.drawCentredString(width / 3, 134, "Chief Executive Officer")
    c.drawCentredString(2 * width / 3, 134, "Chief Technology Officer")
    c.setFont("Helvetica-Oblique", 9)
    c.drawCentredString(width / 2, 88,
                        "Not issued, sponsored or endorsed by any certification vendor.")
    c.drawString(60, 60, f"Certificate No. {data.certificate_id}")
    c.drawString(60, 46, f"Verify at {data.verify_url}")
    c.drawCentredString(width / 2, 60, "Empower. Trust. Verify.")
    _qr(c, data.verify_url, width - 130, 100, 90)
    c.showPage()
    c.save()
    return buf.getvalue()


def _long_date(iso: str) -> str:
    from datetime import date
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"
