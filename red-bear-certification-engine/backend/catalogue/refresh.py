"""One refresh run: fetch each vendor catalogue, parse it, diff it, store the result."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from .diff import apply_status_changes, diff_exams
from .models import Exam, VendorSource
from .storage import CatalogueStore

# parse(vendor_id, html) -> exams found on the vendor's catalogue page
ParserFn = Callable[[str, str], list[Exam]]
FetchFn = Callable[[str], str]


@dataclass(frozen=True)
class SourceResult:
    vendor_id: str
    status: str  # "ok", "skipped", or "error"
    exams_found: int = 0
    changes: int = 0
    message: str = ""


def run_refresh(
    sources: list[VendorSource],
    fetch: FetchFn,
    parsers: dict[str, ParserFn],
    store: CatalogueStore,
    now: datetime | None = None,
) -> list[SourceResult]:
    run_at = now or datetime.now(timezone.utc)
    results: list[SourceResult] = []

    for source in sources:
        if not source.catalogue_url:
            results.append(SourceResult(source.vendor_id, "skipped", message="no catalogue_url configured"))
            continue

        parser = parsers.get(source.vendor_id)
        if parser is None:
            results.append(SourceResult(source.vendor_id, "error", message="no parser registered"))
            continue

        try:
            html = fetch(source.catalogue_url)
            found = parser(source.vendor_id, html)
        except Exception as exc:  # one vendor failing must not stop the others
            results.append(SourceResult(source.vendor_id, "error", message=f"{type(exc).__name__}: {exc}"))
            continue

        if not found:
            results.append(
                SourceResult(source.vendor_id, "error", message="parser returned no exams; catalogue unchanged")
            )
            continue

        current = {e.code: e for e in found}
        previous = store.load_exams(source.vendor_id)
        missing = store.load_missing_runs(source.vendor_id)

        changes, new_missing = diff_exams(previous, current, missing)

        merged = {**previous, **current}
        merged = apply_status_changes(merged, changes)

        store.save_catalogue(source.vendor_id, merged, new_missing)
        store.append_flags(changes, run_at)

        results.append(SourceResult(source.vendor_id, "ok", len(current), len(changes)))

    return results
