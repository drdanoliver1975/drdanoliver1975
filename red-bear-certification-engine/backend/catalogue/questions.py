"""Original practice questions for an exam, tagged to its objectives.

Questions are drafted by Claude from the vendor's public documentation and the
exam objectives. They are original: the model is told not to recall, copy or
paraphrase real exam items. Each question must cite the documentation behind
its answer and be tagged to one or more objectives.

The pool is capped at 3 x the number of questions in the exam.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .models import Exam
from .training import MODEL

POOL_MULTIPLIER = 3
TOOL_NAME = "submit_practice_questions"

SYSTEM_PROMPT = """You write ORIGINAL practice questions for a certification exam.
Rules:
- Base every question on the vendor's public documentation and the numbered objectives given.
- Do not recall, copy, or paraphrase any real exam question. Write new scenarios.
- Match the published question style (single answer, multiple answer, or scenario)
  but do not reproduce any actual item.
- Each question has exactly one correct option unless it is marked multi-answer.
- Give a rationale for the correct answer and cite the documentation URL that supports it.
- Tag each question with the objective numbers it tests (1-based).
Submit all questions by calling the submit_practice_questions tool."""

_QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "stem": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "correct_indexes": {"type": "array", "items": {"type": "integer"}},
                    "rationale": {"type": "string"},
                    "source_urls": {"type": "array", "items": {"type": "string"}},
                    "objective_numbers": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["stem", "options", "correct_indexes", "rationale",
                             "source_urls", "objective_numbers"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}

SUBMIT_QUESTIONS_TOOL = {
    "name": TOOL_NAME,
    "description": "Submit the drafted practice questions.",
    "input_schema": _QUESTION_SCHEMA,
    "strict": True,
}


class QuestionError(Exception):
    pass


@dataclass(frozen=True)
class PracticeQuestion:
    vendor_id: str
    exam_code: str
    stem: str
    options: tuple[str, ...]
    correct_indexes: tuple[int, ...]
    rationale: str
    source_urls: tuple[str, ...]
    objective_numbers: tuple[int, ...]
    origin: str = "original_ai_drafted"
    created_at: str = ""

    @property
    def is_multi_answer(self) -> bool:
        return len(self.correct_indexes) > 1


def pool_cap(questions_per_exam: int | None) -> int:
    """Maximum questions allowed in the pool for one exam: 3 x questions per exam."""
    if not questions_per_exam or questions_per_exam < 1:
        raise QuestionError("questions per exam is unknown; research the exam before drafting")
    return POOL_MULTIPLIER * questions_per_exam


def validate_question(exam: Exam, q: dict[str, Any]) -> str | None:
    """Return a problem description, or None if the question is well formed."""
    n_opts = len(q["options"])
    if n_opts < 4:
        return "needs at least four options"
    if not q["correct_indexes"]:
        return "no correct option given"
    if any(i < 0 or i >= n_opts for i in q["correct_indexes"]):
        return "correct option index out of range"
    if len(set(q["correct_indexes"])) != len(q["correct_indexes"]):
        return "duplicate correct option index"
    if len(q["correct_indexes"]) == 1 and len(q["options"]) != len(set(q["options"])):
        return "duplicate options"
    if not q["source_urls"]:
        return "no documentation source cited"
    if not q["objective_numbers"]:
        return "not tagged to any objective"
    if any(n < 1 or n > len(exam.objectives) for n in q["objective_numbers"]):
        return "objective number out of range"
    return None


def draft_questions(client: Any, exam: Exam, questions_per_exam: int | None,
                    existing_count: int, count: int, max_rounds: int = 3) -> list[PracticeQuestion]:
    """Draft `count` new questions for an exam, respecting the pool cap.

    Invalid questions are sent back to the model with the reason, up to
    `max_rounds` attempts. Returns only the questions that passed validation.
    """
    cap = pool_cap(questions_per_exam)
    if existing_count + count > cap:
        raise QuestionError(
            f"pool would hold {existing_count + count} questions; cap is {cap} "
            f"({POOL_MULTIPLIER} x {questions_per_exam})"
        )
    if not exam.objectives:
        raise QuestionError(f"{exam.code} has no objectives to tag questions against")

    numbered = "\n".join(f"{i}. {o}" for i, o in enumerate(exam.objectives, start=1))
    messages: list[dict[str, Any]] = [{
        "role": "user",
        "content": f"Exam: {exam.title} ({exam.vendor_id} {exam.code})\n"
                   f"Draft {count} questions.\n\nObjectives:\n{numbered}",
    }]
    accepted: list[PracticeQuestion] = []

    for _ in range(max_rounds):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=SYSTEM_PROMPT,
            tools=[SUBMIT_QUESTIONS_TOOL],
            messages=messages,
        )
        if response.stop_reason == "refusal":
            raise QuestionError(f"model declined to draft questions for {exam.code}")

        submissions = [b for b in response.content if b.type == "tool_use" and b.name == TOOL_NAME]
        if not submissions:
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": f"Call {TOOL_NAME} with the questions."})
            continue

        block = submissions[0]
        problems = []
        for idx, q in enumerate(block.input["questions"], start=1):
            problem = validate_question(exam, q)
            if problem:
                problems.append(f"question {idx}: {problem}")
                continue
            accepted.append(PracticeQuestion(
                vendor_id=exam.vendor_id,
                exam_code=exam.code,
                stem=q["stem"],
                options=tuple(q["options"]),
                correct_indexes=tuple(sorted(q["correct_indexes"])),
                rationale=q["rationale"],
                source_urls=tuple(q["source_urls"]),
                objective_numbers=tuple(sorted(set(q["objective_numbers"]))),
                created_at=datetime.now(timezone.utc).isoformat(),
            ))

        if not problems and len(accepted) >= count:
            return accepted[:count]

        messages.append({"role": "assistant", "content": response.content})
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": block.id,
                "is_error": bool(problems),
                "content": ("Rejected: " + "; ".join(problems) if problems else "")
                           + f" Accepted so far: {len(accepted)} of {count}. "
                           f"Draft the remaining {max(count - len(accepted), 0)} and resubmit those.",
            }],
        })

    if len(accepted) >= count:
        return accepted[:count]
    raise QuestionError(f"{exam.code}: only {len(accepted)} of {count} questions passed validation")
