"""Practice question pools: per-module quizzes and three balanced full practice exams."""

from __future__ import annotations

import hashlib
from collections import defaultdict

from catalogue.questions import PracticeQuestion

NUMBER_OF_FULL_EXAMS = 3


def question_key(q: PracticeQuestion) -> str:
    """Stable identity for a question: hash of its stem and options."""
    raw = q.stem + "\x1f" + "\x1f".join(q.options)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def primary_objective(q: PracticeQuestion) -> int:
    return min(q.objective_numbers)


def module_pool(questions: list[PracticeQuestion], objective_number: int) -> list[PracticeQuestion]:
    """Every question tagged to this module's objective (a question may appear in several modules)."""
    return [q for q in questions if objective_number in q.objective_numbers]


def split_full_exams(questions: list[PracticeQuestion]) -> list[list[PracticeQuestion]]:
    """Split the pool into three practice exams, balanced by objective.

    Each question goes into exactly one exam, placed by its primary (lowest)
    objective. The questions for each objective are dealt round-robin across
    the three exams, so every exam tests each objective in about the same
    proportion as the pool.
    """
    exams: list[list[PracticeQuestion]] = [[] for _ in range(NUMBER_OF_FULL_EXAMS)]
    dealt: dict[int, int] = defaultdict(int)
    for q in sorted(questions, key=lambda q: (primary_objective(q), question_key(q))):
        obj = primary_objective(q)
        exams[dealt[obj] % NUMBER_OF_FULL_EXAMS].append(q)
        dealt[obj] += 1
    return exams
