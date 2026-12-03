"""Issue, pay for and download certificates of completion.

Storage and payment are behind small interfaces so tests use fakes and the Azure
(Table/Blob) and Stripe adapters plug in later.
"""

from __future__ import annotations

import secrets
from datetime import date
from typing import Any, Protocol

from .eligibility import completion
from .pdf import STYLES, CertificateData, render_certificate
from .pricing import NoActiveSubscription, Plan, certificate_price_cents


class NotEligible(Exception):
    pass


class PaymentRequired(Exception):
    pass


class CertificateStore(Protocol):
    def get(self, cert_id: str) -> dict[str, Any] | None: ...
    def put(self, cert_id: str, record: dict[str, Any]) -> None: ...
    def scan(self) -> list[dict[str, Any]]: ...


class PaymentGateway(Protocol):
    def create_checkout(self, cert_id: str, student_id: str, amount_cents: int,
                        success_url: str, cancel_url: str) -> str: ...


class CertificateService:
    def __init__(self, store: CertificateStore, gateway: PaymentGateway, base_url: str):
        self.store = store
        self.gateway = gateway
        self.base_url = base_url.rstrip("/")

    def issue(self, *, student_id: str, student_name: str, course_title: str,
              full_exam_scores: list[float], plan: Plan, style: str = "modern",
              today: date | None = None) -> dict[str, Any]:
        if style not in STYLES:
            raise ValueError(f"style must be one of {STYLES}")
        result = completion(full_exam_scores)
        if not result.complete:
            raise NotEligible(f"average {result.average}% is below the pass average")
        price = certificate_price_cents(plan)  # raises NoActiveSubscription
        cert_id = self._new_certificate_id()
        record = {
            "certificate_id": cert_id,
            "student_id": student_id,
            "student_name": student_name,
            "course_title": course_title,
            "average_score": result.average,
            "completed_on": (today or date.today()).isoformat(),
            "plan": plan.value,
            "style": style,
            "price_cents": price,
            "paid": price == 0,  # annual plan: no payment needed
        }
        self.store.put(cert_id, record)
        return record

    def checkout(self, *, cert_id: str, student_id: str) -> str:
        record = self._owned(cert_id, student_id)
        if record["price_cents"] == 0:
            raise ValueError("this certificate is free on your plan; download it directly")
        if record["paid"]:
            raise ValueError("this certificate is already paid for")
        return self.gateway.create_checkout(
            cert_id, student_id, record["price_cents"],
            success_url=f"{self.base_url}/certificates/{cert_id}?paid=1",
            cancel_url=f"{self.base_url}/certificates/{cert_id}",
        )

    def mark_paid(self, cert_id: str) -> None:
        record = self.store.get(cert_id)
        if record is None:
            raise KeyError(cert_id)
        record["paid"] = True
        self.store.put(cert_id, record)

    def download(self, *, cert_id: str, student_id: str, active_plan: Plan) -> bytes:
        record = self._owned(cert_id, student_id)
        if record["price_cents"] == 0 and active_plan is not Plan.ANNUAL:
            raise NoActiveSubscription("free certificates need an active annual plan")
        if not record["paid"]:
            raise PaymentRequired("pay for this certificate before downloading it")
        return render_certificate(CertificateData(
            certificate_id=cert_id,
            student_name=record["student_name"],
            course_title=record["course_title"],
            completed_on=record["completed_on"],
            average_score=record["average_score"],
            verify_url=self.verify_url(cert_id),
            style=record["style"],
        ))

    def verify_url(self, cert_id: str) -> str:
        return f"{self.base_url}/verify/{cert_id}"

    def verify(self, cert_id: str) -> dict[str, Any] | None:
        """Public check for the QR code. Shows only what a third party needs to confirm the certificate."""
        record = self.store.get(cert_id)
        if record is None:
            return None
        return {
            "certificate_id": cert_id,
            "student_name": record["student_name"],
            "course_title": record["course_title"],
            "completed_on": record["completed_on"],
            "issued_by": "Red Bear AI Digital Academy",
        }

    def register(self) -> list[dict[str, Any]]:
        """Every completion and its certificate details, for the company's register."""
        keys = ("certificate_id", "student_id", "student_name", "course_title", "average_score",
                "completed_on", "plan", "style", "price_cents", "paid")
        return sorted(
            ({k: r[k] for k in keys} for r in self.store.scan()),
            key=lambda r: (r["completed_on"], r["certificate_id"]),
        )

    def _new_certificate_id(self) -> str:
        # One certificate, one student: an ID is never reused for another record.
        while True:
            cert_id = secrets.token_urlsafe(12)
            if self.store.get(cert_id) is None:
                return cert_id

    def certificates_for_student(self, student_id: str) -> list[dict[str, Any]]:
        """A student can hold many certificates; each row belongs to exactly one student."""
        return [r for r in self.register() if r["student_id"] == student_id]

    def _owned(self, cert_id: str, student_id: str) -> dict[str, Any]:
        record = self.store.get(cert_id)
        if record is None or record["student_id"] != student_id:
            raise KeyError(cert_id)  # same answer for missing and not-owned
        return record
