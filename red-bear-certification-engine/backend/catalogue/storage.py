"""Storage for the catalogue, per-vendor state, and flags.

Two implementations:
- InMemoryCatalogueStore: used by the unit tests.
- TableCatalogueStore: Azure Table Storage, used by the Function App.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict
from datetime import datetime
from typing import Protocol

from .models import Change, Exam, ExamStatus
from .training import Course, course_from_dict, course_to_dict


class CatalogueStore(Protocol):
    def load_exams(self, vendor_id: str) -> dict[str, Exam]: ...

    def load_missing_runs(self, vendor_id: str) -> dict[str, int]: ...

    def save_catalogue(
        self, vendor_id: str, exams: dict[str, Exam], missing_runs: dict[str, int]
    ) -> None: ...

    def append_flags(self, changes: list[Change], run_at: datetime) -> None: ...

    def list_flags(self, vendor_id: str | None = None) -> list[dict]: ...

    def load_course(self, vendor_id: str, exam_code: str) -> Course | None: ...

    def save_course(self, course: Course) -> None: ...


class InMemoryCatalogueStore:
    def __init__(self) -> None:
        self._exams: dict[str, dict[str, Exam]] = {}
        self._missing: dict[str, dict[str, int]] = {}
        self._flags: list[dict] = []
        self._courses: dict[tuple[str, str], Course] = {}

    def load_course(self, vendor_id, exam_code):
        return self._courses.get((vendor_id, exam_code))

    def save_course(self, course):
        self._courses[(course.vendor_id, course.exam_code)] = course

    def load_exams(self, vendor_id: str) -> dict[str, Exam]:
        return dict(self._exams.get(vendor_id, {}))

    def load_missing_runs(self, vendor_id: str) -> dict[str, int]:
        return dict(self._missing.get(vendor_id, {}))

    def save_catalogue(self, vendor_id, exams, missing_runs):
        self._exams[vendor_id] = dict(exams)
        self._missing[vendor_id] = dict(missing_runs)

    def append_flags(self, changes, run_at):
        for c in changes:
            self._flags.append({**asdict(c), "change_type": c.change_type.value, "run_at": run_at.isoformat()})

    def list_flags(self, vendor_id=None):
        return [f for f in self._flags if vendor_id is None or f["vendor_id"] == vendor_id]


class TableCatalogueStore:
    """Azure Table Storage layout.

    Exams:       PartitionKey=vendor_id, RowKey=exam code (sanitised), JSON-free columns
    VendorState: PartitionKey=vendor_id, RowKey="missing_runs", JSON in "data"
    Flags:       PartitionKey=vendor_id, RowKey="<run ISO time>_<uuid>", one row per change
    """

    EXAMS = "Exams"
    STATE = "VendorState"
    FLAGS = "Flags"
    COURSES = "Courses"  # PartitionKey=vendor_id, RowKey=exam code (sanitised), JSON in "data"

    def __init__(self, service_client) -> None:
        # service_client: azure.data.tables.TableServiceClient
        self._svc = service_client
        for name in (self.EXAMS, self.STATE, self.FLAGS, self.COURSES):
            self._svc.create_table_if_not_exists(name)

    def load_course(self, vendor_id, exam_code):
        table = self._svc.get_table_client(self.COURSES)
        try:
            row = table.get_entity(partition_key=vendor_id, row_key=self._row_key(exam_code))
        except Exception:
            return None
        return course_from_dict(json.loads(row["data"]))

    def save_course(self, course):
        table = self._svc.get_table_client(self.COURSES)
        table.upsert_entity({
            "PartitionKey": course.vendor_id,
            "RowKey": self._row_key(course.exam_code),
            "data": json.dumps(course_to_dict(course)),
        })

    @staticmethod
    def _row_key(code: str) -> str:
        # Table row keys cannot contain / \ # ? or control characters.
        return "".join("_" if ch in "/\\#?" else ch for ch in code)

    def load_exams(self, vendor_id):
        table = self._svc.get_table_client(self.EXAMS)
        exams: dict[str, Exam] = {}
        for row in table.query_entities(f"PartitionKey eq '{vendor_id}'"):
            objectives = tuple(json.loads(row.get("objectives", "[]")))
            exams[row["code"]] = Exam(
                vendor_id=vendor_id,
                code=row["code"],
                title=row["title"],
                status=ExamStatus(row.get("status", "active")),
                retirement_date=row.get("retirement_date") or None,
                objectives=objectives,
            )
        return exams

    def load_missing_runs(self, vendor_id):
        table = self._svc.get_table_client(self.STATE)
        try:
            row = table.get_entity(partition_key=vendor_id, row_key="missing_runs")
        except Exception:
            return {}
        return json.loads(row.get("data", "{}"))

    def save_catalogue(self, vendor_id, exams, missing_runs):
        table = self._svc.get_table_client(self.EXAMS)
        for exam in exams.values():
            table.upsert_entity(
                {
                    "PartitionKey": vendor_id,
                    "RowKey": self._row_key(exam.code),
                    "code": exam.code,
                    "title": exam.title,
                    "status": exam.status.value,
                    "retirement_date": exam.retirement_date or "",
                    "objectives": json.dumps(list(exam.objectives)),
                }
            )
        state = self._svc.get_table_client(self.STATE)
        state.upsert_entity(
            {"PartitionKey": vendor_id, "RowKey": "missing_runs", "data": json.dumps(missing_runs)}
        )

    def append_flags(self, changes, run_at):
        table = self._svc.get_table_client(self.FLAGS)
        for c in changes:
            table.create_entity(
                {
                    "PartitionKey": c.vendor_id,
                    "RowKey": f"{run_at.isoformat()}_{uuid.uuid4().hex}",
                    "exam_code": c.exam_code,
                    "change_type": c.change_type.value,
                    "detail": c.detail,
                    "run_at": run_at.isoformat(),
                    "acknowledged": False,
                }
            )

    def list_flags(self, vendor_id=None):
        table = self._svc.get_table_client(self.FLAGS)
        query = f"PartitionKey eq '{vendor_id}'" if vendor_id else None
        return [dict(row) for row in table.query_entities(query)] if query else [
            dict(row) for row in table.list_entities()
        ]
