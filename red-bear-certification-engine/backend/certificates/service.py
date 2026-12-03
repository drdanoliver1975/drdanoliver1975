"""Issue, pay for and download certificates of completion.

Storage and payment are behind small interfaces so tests use fakes and the Azure
(Table/Blob) and Stripe adapters plug in later.
"""

from __future__ import annotations

import secrets
from datetime import date
from typing import Any, Protocol

from .eligibility import completion
from .pdf import CertificateData, render_certificate
from .pricing import NoActiveSubscription, Plan, certificate_price_cents


class NotEligible(Exception):
    pass


class PaymentRequired(Exception):
    pass


class CertificateStore(Protocol):
    def get(self, cert_id: str) -> dict[str, Any] | None: ...
    def put(self, cert_id: str, record: dict[str, Any]) -> None: ...


class PaymentGateway(Protocol):
    def create_checkout(self, cert_id: str, student_id: str, amount_cents: int,
                        success_url: str, cancel_url: str) -> str: ...


class CertificateService:
    def __init__(self, store: CertificateStore, gateway: PaymentGateway, base_url: str):
        self.store = store
        self.gateway = gateway
        self.base_url = base_url.rstrip("/")

    def issue(self, *, student_id: str, student_name: str, course_title: str,
              full_exam_scores: list[float], plan: Plan, today: date | None = None) -> dict[str, Any]:
        result = completion(full_exam_scores)
        if not result.complete:
            raise NotEligible(f"average {result.average}% is below the pass average")
        price = certificate_price_cents(plan)  # raises NoActiveSubscription
        cert_id = secrets.token_urlsafe(12)
        record = {
            "certificate_id": cert_id,
            "student_id": student_id,
            "student_name": student_name,
            "course_title": course_title,
            "average_score": result.average,
            "completed_on": (today or date.today()).isoformat(),
            "plan": plan.value,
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
            verify_url=f"{self.base_url}/verify/{cert_id}",
        ))

    def _owned(self, cert_id: str, student_id: str) -> dict[str, Any]:
        record = self.store.get(cert_id)
        if record is None or record["student_id"] != student_id:
            raise KeyError(cert_id)  # same answer for missing and not-owned
        return record
