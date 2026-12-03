"""Pure change detection between the stored catalogue and a fresh vendor scrape."""

from __future__ import annotations

from dataclasses import replace

from .models import ChangeType, Change, Exam, ExamStatus

# An exam must be missing from the vendor list this many consecutive runs
# before it is flagged as retired. One missed scrape is usually a page
# layout change or a transient fault, not a retirement.
DEFAULT_RETIRE_AFTER_RUNS = 2


def diff_exams(
    previous: dict[str, Exam],
    current: dict[str, Exam],
    missing_runs: dict[str, int],
    retire_after: int = DEFAULT_RETIRE_AFTER_RUNS,
) -> tuple[list[Change], dict[str, int]]:
    """Compare one vendor's stored exams with the latest scrape.

    Returns the changes to flag and the updated missing-run counters.
    """
    changes: list[Change] = []
    new_missing: dict[str, int] = {}

    for code, exam in current.items():
        old = previous.get(code)
        if old is None:
            changes.append(Change(exam.vendor_id, code, ChangeType.NEW_EXAM, exam.title))
            continue

        if old.title != exam.title or old.objectives != exam.objectives:
            changes.append(
                Change(exam.vendor_id, code, ChangeType.EXAM_UPDATED, "title or objectives changed")
            )

        if exam.status != old.status and exam.status == ExamStatus.RETIRING:
            changes.append(
                Change(exam.vendor_id, code, ChangeType.RETIREMENT_ANNOUNCED, "status set to retiring")
            )
        if exam.retirement_date and exam.retirement_date != old.retirement_date:
            changes.append(
                Change(
                    exam.vendor_id,
                    code,
                    ChangeType.RETIREMENT_ANNOUNCED,
                    f"retirement date {exam.retirement_date}",
                )
            )
        if exam.status != old.status and exam.status == ExamStatus.RETIRED:
            changes.append(Change(exam.vendor_id, code, ChangeType.EXAM_RETIRED, "status set to retired"))

    # Only judge removals when the scrape returned something. An empty scrape
    # means the parser or the page is broken, not that every exam was retired.
    if current:
        for code, old in previous.items():
            if code in current:
                continue
            runs = missing_runs.get(code, 0) + 1
            new_missing[code] = runs
            if runs == retire_after:
                changes.append(
                    Change(
                        old.vendor_id,
                        code,
                        ChangeType.EXAM_RETIRED,
                        f"absent from vendor list for {runs} consecutive runs; confirm",
                    )
                )

    return changes, new_missing


def apply_status_changes(merged: dict[str, Exam], changes: list[Change]) -> dict[str, Exam]:
    """Mark exams as retired where the diff decided they are gone."""
    result = dict(merged)
    for change in changes:
        if change.change_type == ChangeType.EXAM_RETIRED and change.exam_code in result:
            result[change.exam_code] = replace(result[change.exam_code], status=ExamStatus.RETIRED)
    return result
