"""Completion rule: all three full practice exams taken, and their average reaches the pass average."""

from __future__ import annotations

from dataclasses import dataclass

FULL_EXAMS_REQUIRED = 3
PASS_AVERAGE = 75.0


@dataclass(frozen=True)
class Completion:
    complete: bool
    average: float


def completion(full_exam_scores: list[float]) -> Completion:
    """Scores are the percentages from the three full practice exams, one per exam taken."""
    if len(full_exam_scores) != FULL_EXAMS_REQUIRED:
        raise ValueError(f"expected {FULL_EXAMS_REQUIRED} full exam scores, got {len(full_exam_scores)}")
    average = sum(full_exam_scores) / FULL_EXAMS_REQUIRED
    return Completion(complete=average >= PASS_AVERAGE, average=round(average, 1))
