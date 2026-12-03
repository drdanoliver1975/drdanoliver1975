"""Course structure: one module per exam objective, broken into bite-sized chunks.

Chunks are authored content. Each must take 15 minutes or less. Modules
start with an overview, and key facts are distilled from the module's
practice questions (distillation is not built yet, so key_facts may be empty).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from catalogue.models import Exam

MAX_CHUNK_MINUTES = 15


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    title: str
    minutes: int
    text: str
    analogy: str = ""
    real_world_example: str = ""
    sources: tuple[str, ...] = ()  # vendor documentation URLs the chunk is based on

    def __post_init__(self) -> None:
        if not 1 <= self.minutes <= MAX_CHUNK_MINUTES:
            raise ValueError(f"chunk {self.chunk_id} is {self.minutes} minutes; max is {MAX_CHUNK_MINUTES}")


@dataclass(frozen=True)
class ModuleDef:
    module_id: str
    objective_number: int  # 1-based, matches objective tags on questions
    objective_text: str
    overview: str
    chunks: tuple[Chunk, ...] = ()
    key_facts: tuple[str, ...] = ()


@dataclass(frozen=True)
class ExamOverview:
    level: str
    prerequisites: tuple[str, ...]
    leads_to: tuple[str, ...]
    technologies: tuple[str, ...]
    formats: tuple[str, ...]
    question_types: tuple[str, ...]
    where_to_sit: str
    question_count: int | None
    duration_minutes: int | None


@dataclass(frozen=True)
class CourseDef:
    vendor_id: str
    exam_code: str
    overview: ExamOverview | None
    modules: tuple[ModuleDef, ...] = field(default_factory=tuple)


def build_modules(exam: Exam) -> tuple[ModuleDef, ...]:
    """One module per objective. Chunks and key facts are attached later."""
    return tuple(
        ModuleDef(
            module_id=f"{exam.code}-obj{i}",
            objective_number=i,
            objective_text=text,
            overview=f"This module covers: {text}",
        )
        for i, text in enumerate(exam.objectives, start=1)
    )
