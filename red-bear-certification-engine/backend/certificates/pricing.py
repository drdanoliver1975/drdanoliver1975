"""Certificate price by subscription plan. Annual subscribers download free; monthly pay USD 5."""

from __future__ import annotations

from enum import Enum


class Plan(Enum):
    NONE = "none"
    MONTHLY = "monthly"
    ANNUAL = "annual"


MONTHLY_CERTIFICATE_CENTS = 500


class NoActiveSubscription(PermissionError):
    pass


def certificate_price_cents(plan: Plan) -> int:
    if plan is Plan.ANNUAL:
        return 0
    if plan is Plan.MONTHLY:
        return MONTHLY_CERTIFICATE_CENTS
    raise NoActiveSubscription("an active subscription is required for a certificate")
