"""Grading for module quizzes and full practice exams, with suggested review."""

from __future__ import annotations

from dataclasses import dataclass, field

from catalogue.questions import PracticeQuestion

from .course import ModuleDef
from .practice import primary_objective, question_key

GRADE_BANDS = ((90, "A"), (80, "B"), (70, "C"), (60, "D"), (0, "F"))
DEFAULT_EXAM_PASS_MARK = 75.0
DEFAULT_MODULE_PASS_MARK = 80.0


def letter_grade(percent: float) -> str:
    for floor, letter in GRADE_BANDS:
        if percent >= floor:
            return letter
    return "F"


@dataclass(frozen=True)
class QuestionResult:
    key: str
    correct: bool
    objective_numbers: tuple[int, ...]
    rationale: str


@dataclass
class QuizResult:
    score_pct: float
    results: list[QuestionResult]
    per_objective_pct: dict[int, float]
    wrong_objectives: tuple[int, ...] = ()


@dataclass
class PracticeExamResult:
    score_pct: float
    grade: str
    passed: bool
    per_objective: dict[int, tuple[float, str]] = field(default_factory=dict)  # pct, letter


def _is_correct(q: PracticeQuestion, chosen: tuple[int, ...] | None) -> bool:
    return chosen is not None and set(chosen) == set(q.correct_indexes)


def _per_objective(results: list[QuestionResult], questions_by_key: dict[str, PracticeQuestion]) -> dict[int, float]:
    tallies: dict[int, list[bool]] = {}
    for r in results:
        # Score each question under its primary objective only, so multi-tagged
        # questions are not counted twice in the objective breakdown.
        primary = min(r.objective_numbers)
        tallies.setdefault(primary, []).append(r.correct)
    return {obj: 100.0 * sum(v) / len(v) for obj, v in sorted(tallies.items())}


def grade_quiz(questions: list[PracticeQuestion],
               answers: dict[str, tuple[int, ...] | None]) -> QuizResult:
    """Grade answers keyed by question_key. Unanswered questions count as wrong."""
    by_key = {question_key(q): q for q in questions}
    results = []
    for key, q in by_key.items():
        chosen = answers.get(key)
        results.append(QuestionResult(key, _is_correct(q, chosen), q.objective_numbers, q.rationale))
    correct = sum(r.correct for r in results)
    score = 100.0 * correct / len(results) if results else 0.0
    per_obj = _per_objective(results, by_key)
    wrong = tuple(sorted({min(r.objective_numbers) for r in results if not r.correct}))
    return QuizResult(score, results, per_obj, wrong)


def grade_full_exam(questions: list[PracticeQuestion], answers: dict[str, tuple[int, ...] | None],
                    pass_mark: float = DEFAULT_EXAM_PASS_MARK) -> PracticeExamResult:
    quiz = grade_quiz(questions, answers)
    per_objective = {obj: (pct, letter_grade(pct)) for obj, pct in quiz.per_objective_pct.items()}
    return PracticeExamResult(
        score_pct=quiz.score_pct,
        grade=letter_grade(quiz.score_pct),
        passed=quiz.score_pct >= pass_mark,
        per_objective=per_objective,
    )


def suggested_reading(quiz: QuizResult, modules: tuple[ModuleDef, ...]) -> list[str]:
    """Chunk IDs to revisit for the objectives the student got wrong."""
    wanted = set(quiz.wrong_objectives)
    chunks: list[str] = []
    for m in modules:
        if m.objective_number in wanted:
            chunks.extend(c.chunk_id for c in m.chunks)
    return chunks


def review_facts(modules: tuple[ModuleDef, ...], objectives: tuple[int, ...]) -> list[str]:
    """Key facts for the given objectives, in module order."""
    wanted = set(objectives)
    return [fact for m in modules if m.objective_number in wanted for fact in m.key_facts]
