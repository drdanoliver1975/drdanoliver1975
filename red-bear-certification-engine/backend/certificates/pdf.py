"""Render a certificate of completion as PDF bytes.

PLACEHOLDER LAYOUT. Replace the drawing code with the official Red Bear AI Digital
Academy template once it is supplied. The content fields and the wording about
vendor endorsement must stay.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


@dataclass(frozen=True)
class CertificateData:
    certificate_id: str
    student_name: str
    course_title: str
    completed_on: str  # ISO date, e.g. 2026-12-03
    average_score: float
    verify_url: str


def render_certificate(data: CertificateData) -> bytes:
    buf = BytesIO()
    width, height = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(width, height))
    c.setStrokeColorRGB(0.45, 0.0, 0.0)
    c.setLineWidth(6)
    c.rect(30, 30, width - 60, height - 60)
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(width / 2, height - 110, "Certificate of Completion")
    c.setFont("Helvetica", 16)
    c.drawCentredString(width / 2, height - 160, "This certifies that")
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(width / 2, height - 200, data.student_name)
    c.setFont("Helvetica", 16)
    c.drawCentredString(width / 2, height - 240, f"has completed the practice exams for {data.course_title}")
    c.drawCentredString(width / 2, height - 265,
                        f"Average score {data.average_score:.1f}% across three full practice exams")
    c.drawCentredString(width / 2, height - 290, f"Completed {data.completed_on}")
    c.setFont("Helvetica-Oblique", 11)
    c.drawCentredString(width / 2, 90,
                        "Issued by Red Bear AI Digital Academy. Not issued, sponsored or endorsed by any certification vendor.")
    c.drawCentredString(width / 2, 74, f"Certificate ID {data.certificate_id}. Verify at {data.verify_url}")
    c.showPage()
    c.save()
    return buf.getvalue()
