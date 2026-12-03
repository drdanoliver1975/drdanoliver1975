"""Domain types for the certification catalogue."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ExamStatus(str, Enum):
    ACTIVE = "active"
    RETIRING = "retiring"  # vendor has announced a retirement date
    RETIRED = "retired"


class ChangeType(str, Enum):
    NEW_EXAM = "new_exam"
    EXAM_UPDATED = "exam_updated"
    RETIREMENT_ANNOUNCED = "retirement_announced"
    EXAM_RETIRED = "exam_retired"  # absent from vendor list for several runs


@dataclass(frozen=True)
class Exam:
    vendor_id: str
    code: str
    title: str
    status: ExamStatus = ExamStatus.ACTIVE
    retirement_date: str | None = None  # ISO 8601 date, as published by the vendor
    objectives: tuple[str, ...] = ()


@dataclass(frozen=True)
class Change:
    vendor_id: str
    exam_code: str
    change_type: ChangeType
    detail: str


@dataclass(frozen=True)
class VendorSource:
    vendor_id: str
    name: str
    catalogue_url: str | None  # None until the vendor's catalogue page is confirmed
