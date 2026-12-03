"""Step one of course creation: AI research into the certification itself.

The model searches the web (preferring the vendor's own pages) and reports:
the exam title, the vendor's exam code, the exam totals (questions, duration,
passing score), and the numbered exam objectives. Only then is a course drafted,
from that profile (see create_course).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .models import Exam
from .training import MODEL, Course, generate_course

SUBMIT_TOOL = "submit_exam_profile"

RESEARCH_SYSTEM_PROMPT = """You research professional certification exams.
Use web_search, preferring the vendor's official certification pages. Establish:
- the exam's full title,
- the vendor's exam code exactly as the vendor publishes it,
- the totals: number of questions, duration in minutes, and passing score,
- the exam objectives, as the vendor lists them, one per item.
Do not invent figures. If a total is not published, leave it null. When research
is complete, call submit_exam_profile with what you found and the URLs you used."""

_PROFILE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "exam_code": {"type": "string"},
        "total_questions": {"type": ["integer", "null"]},
        "duration_minutes": {"type": ["integer", "null"]},
        "passing_score": {"type": ["string", "null"]},
        "objectives": {"type": "array", "items": {"type": "string"}},
        "sources": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "exam_code", "total_questions", "duration_minutes",
                 "passing_score", "objectives", "sources"],
    "additionalProperties": False,
}

SUBMIT_PROFILE_TOOL = {
    "name": SUBMIT_TOOL,
    "description": "Submit the researched exam profile once research is complete.",
    "input_schema": _PROFILE_SCHEMA,
    "strict": True,
}

WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search", "max_uses": 6}


class ResearchError(Exception):
    pass


@dataclass(frozen=True)
class ExamProfile:
    vendor_id: str
    exam_code: str
    title: str
    total_questions: int | None
    duration_minutes: int | None
    passing_score: str | None
    objectives: tuple[str, ...]
    sources: tuple[str, ...]
    researched_at: str


def research_exam(client: Any, vendor_id: str, vendor_name: str, exam_hint: str,
                  max_rounds: int = 4) -> ExamProfile:
    """Research one certification with web search and return its profile."""
    messages: list[dict[str, Any]] = [{
        "role": "user",
        "content": f"Vendor: {vendor_name}\nCertification to research: {exam_hint}",
    }]

    for _ in range(max_rounds):
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=RESEARCH_SYSTEM_PROMPT,
            tools=[WEB_SEARCH_TOOL, SUBMIT_PROFILE_TOOL],
            messages=messages,
        )

        if response.stop_reason == "refusal":
            raise ResearchError(f"model declined to research {exam_hint}")

        # Server-side web search can pause a long turn; resume it unchanged.
        if response.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": response.content})
            continue

        submissions = [b for b in response.content if b.type == "tool_use" and b.name == SUBMIT_TOOL]
        if not submissions:
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": f"Research {exam_hint}, then call {SUBMIT_TOOL}."})
            continue

        data = submissions[0].input
        if not data["objectives"]:
            messages.append({"role": "assistant", "content": response.content})
            messages.append({
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": submissions[0].id,
                    "is_error": True,
                    "content": "No objectives were given. Find the vendor's objectives and resubmit.",
                }],
            })
            continue

        return ExamProfile(
            vendor_id=vendor_id,
            exam_code=data["exam_code"],
            title=data["title"],
            total_questions=data["total_questions"],
            duration_minutes=data["duration_minutes"],
            passing_score=data["passing_score"],
            objectives=tuple(data["objectives"]),
            sources=tuple(data["sources"]),
            researched_at=datetime.now(timezone.utc).isoformat(),
        )

    raise ResearchError(f"could not complete research for {exam_hint} in {max_rounds} rounds")


def create_course(client: Any, vendor_id: str, vendor_name: str, exam_hint: str
                  ) -> tuple[ExamProfile, Course]:
    """Research the certification first, then draft the course from that research."""
    profile = research_exam(client, vendor_id, vendor_name, exam_hint)
    exam = Exam(vendor_id=vendor_id, code=profile.exam_code, title=profile.title,
                objectives=profile.objectives)
    course = generate_course(client, exam)
    return profile, course
