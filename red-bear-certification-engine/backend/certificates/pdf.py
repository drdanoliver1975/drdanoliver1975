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
    c.setFont(title_font, 30)
    c.drawCentredString(width / 2, height - 110, "Certificate of Completion")
    c.setFont(body_font, 16)
    c.drawCentredString(width / 2, height - 160, "This certifies that")
    c.setFont(name_font, 26)
    c.drawCentredString(width / 2, height - 200, data.student_name)
    c.setFont(body_font, 16)
    c.drawCentredString(width / 2, height - 240, f"has completed the practice exams for {data.course_title}")
    c.drawCentredString(width / 2, height - 265,
                        f"Average score {data.average_score:.1f}% across three full practice exams")
    c.drawCentredString(width / 2, height - 290, f"Completed {data.completed_on}")
    c.setFont("Helvetica-Oblique", 11)
    c.drawCentredString(width / 2, 90,
                        "Issued by Red Bear AI Digital Academy. Not issued, sponsored or endorsed by any certification vendor.")
    c.drawCentredString(width / 2, 74, f"Certificate ID {data.certificate_id}. Verify at {data.verify_url}")
    _qr(c, data.verify_url, width - 130, 100, 90)
    c.showPage()
    c.save()
    return buf.getvalue()
