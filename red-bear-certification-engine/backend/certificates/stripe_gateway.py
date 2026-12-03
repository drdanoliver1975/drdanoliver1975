"""Stripe adapter: Checkout for one-off certificate payments, and webhook verification."""

from __future__ import annotations

from typing import Any

import stripe


class StripeGateway:
    def __init__(self, api_key: str, webhook_secret: str):
        self._client = stripe.StripeClient(api_key)
        self._webhook_secret = webhook_secret

    def create_checkout(self, cert_id: str, student_id: str, amount_cents: int,
                        success_url: str, cancel_url: str) -> str:
        session = self._client.v1.checkout.sessions.create(params={
            "mode": "payment",
            "line_items": [{
                "quantity": 1,
                "price_data": {
                    "currency": "usd",
                    "unit_amount": amount_cents,
                    "product_data": {"name": "Certificate of completion"},
                },
            }],
            "metadata": {"certificate_id": cert_id, "student_id": student_id},
            "success_url": success_url,
            "cancel_url": cancel_url,
        })
        return session.url

    def parse_webhook(self, payload: bytes, signature: str) -> Any:
        return stripe.Webhook.construct_event(payload, signature, self._webhook_secret)


def paid_certificate_id(event: Any) -> str | None:
    """Return the certificate id for a completed Checkout session, else None."""
    if event["type"] != "checkout.session.completed":
        return None
    session = event["data"]["object"]
    if session.get("payment_status") != "paid":
        return None
    return (session.get("metadata") or {}).get("certificate_id")
