"""Training status for each exam, and AI-generated course drafts.

Status rules (evaluated in this order):
  RETIRED          - the exam is retired.
  NOT_AVAILABLE    - no course has been built for the exam.
  PENDING_REFRESH  - the vendor's objectives changed after the course was built.
  AVAILABLE        - a course exists and matches the current objectives.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Protocol

from .models import Exam, ExamStatus

MODEL = "claude-opus-5-5"
TOOL_NAME = "submit_course"

SYSTEM_PROMPT = """You write certification training courses for exam candidates.
You are given an exam and its numbered objectives. Produce a course whose lessons
teach the material the objectives describe. Every objective must be covered by at
least one lesson, cited by its number in objective_numbers. Do not invent exam
content beyond the objectives. Submit the course by calling the submit_course tool."""

_COURSE_SCHEMA = {
    "type": "object",
    "properties": {
        "modules": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "lessons": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "body": {"type": "string"},
                                "objective_numbers": {"type": "array", "items": {"type": "integer"}},
                            },
                            "required": ["title", "body", "objective_numbers"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["title", "lessons"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["modules"],
    "additionalProperties": False,
}

SUBMIT_COURSE_TOOL = {
    "name": TOOL_NAME,
    "description": "Submit the completed training course for this exam.",
    "input_schema": _COURSE_SCHEMA,
    "strict": True,
}


class TrainingStatus(str, Enum):
    AVAILABLE = "available"
    NOT_AVAILABLE = "not_available"
    PENDING_REFRESH = "pending_refresh"
    RETIRED = "retired"


class CourseGenerationError(Exception):
    pass


def objectives_hash(exam: Exam) -> str:
    payload = json.dumps(list(exam.objectives), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Lesson:
    title: str
    body: str
    objective_numbers: tuple[int, ...]


@dataclass(frozen=True)
class Module:
    title: str
    lessons: tuple[Lesson, ...]


@dataclass(frozen=True)
class Course:
    vendor_id: str
    exam_code: str
    objectives_hash: str  # hash of the objectives this course was built against
    modules: tuple[Module, ...]
    generated_at: str


def derive_status(exam: Exam, course: Course | None) -> TrainingStatus:
    if exam.status == ExamStatus.RETIRED:
        return TrainingStatus.RETIRED
    if course is None:
        return TrainingStatus.NOT_AVAILABLE
    if course.objectives_hash != objectives_hash(exam):
        return TrainingStatus.PENDING_REFRESH
    return TrainingStatus.AVAILABLE


def uncovered_objectives(exam: Exam, course: Course) -> list[int]:
    """Objective numbers (1-based) that no lesson cites."""
    covered = {n for m in course.modules for l in m.lessons for n in l.objective_numbers}
    return [i for i in range(1, len(exam.objectives) + 1) if i not in covered]


def _course_from_input(exam: Exam, data: dict[str, Any]) -> Course:
    modules = tuple(
        Module(
            title=m["title"],
            lessons=tuple(
                Lesson(
                    title=l["title"],
                    body=l["body"],
                    objective_numbers=tuple(
                        n for n in l["objective_numbers"] if 1 <= n <= len(exam.objectives)
                    ),
                )
                for l in m["lessons"]
            ),
        )
        for m in data["modules"]
    )
    return Course(
        vendor_id=exam.vendor_id,
        exam_code=exam.code,
        objectives_hash=objectives_hash(exam),
        modules=modules,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


def _exam_prompt(exam: Exam) -> str:
    numbered = "\n".join(f"{i}. {o}" for i, o in enumerate(exam.objectives, start=1))
    return f"Exam: {exam.title} ({exam.vendor_id} {exam.code})\n\nObjectives:\n{numbered}"


def generate_course(client: Any, exam: Exam, max_rounds: int = 3) -> Course:
    """Draft a course for an exam with Claude, checking objective coverage.

    `client` is an anthropic.Anthropic instance. If a draft leaves objectives
    uncovered, the gaps are sent back to the model for revision, up to
    `max_rounds` attempts.
    """
    if not exam.objectives:
        raise CourseGenerationError(f"{exam.code} has no objectives to teach")

    messages: list[dict[str, Any]] = [{"role": "user", "content": _exam_prompt(exam)}]
    last_missing: list[int] = []

    for _ in range(max_rounds):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=SYSTEM_PROMPT,
            tools=[SUBMIT_COURSE_TOOL],
            messages=messages,
        )

        if response.stop_reason == "refusal":
            raise CourseGenerationError(f"model declined to generate a course for {exam.code}")

        submissions = [b for b in response.content if b.type == "tool_use" and b.name == TOOL_NAME]
        if not submissions:
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": f"Call the {TOOL_NAME} tool with the course."})
            continue

        block = submissions[0]
        course = _course_from_input(exam, block.input)
        last_missing = uncovered_objectives(exam, course)
        if not last_missing:
            return course

        messages.append({"role": "assistant", "content": response.content})
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": block.id,
                "is_error": True,
                "content": f"Objectives not covered by any lesson: {last_missing}. "
                           "Revise the course so every objective is cited, then resubmit.",
            }],
        })

    raise CourseGenerationError(
        f"{exam.code}: objectives still uncovered after {max_rounds} rounds: {last_missing}"
    )


def course_to_dict(course: Course) -> dict[str, Any]:
    return {
        "vendor_id": course.vendor_id,
        "exam_code": course.exam_code,
        "objectives_hash": course.objectives_hash,
        "generated_at": course.generated_at,
        "modules": [
            {
                "title": m.title,
                "lessons": [
                    {"title": l.title, "body": l.body, "objective_numbers": list(l.objective_numbers)}
                    for l in m.lessons
                ],
            }
            for m in course.modules
        ],
    }


def course_from_dict(data: dict[str, Any]) -> Course:
    return Course(
        vendor_id=data["vendor_id"],
        exam_code=data["exam_code"],
        objectives_hash=data["objectives_hash"],
        generated_at=data["generated_at"],
        modules=tuple(
            Module(
                title=m["title"],
                lessons=tuple(
                    Lesson(l["title"], l["body"], tuple(l["objective_numbers"])) for l in m["lessons"]
                ),
            )
            for m in data["modules"]
        ),
    )
