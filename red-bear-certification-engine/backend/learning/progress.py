"""Per-student progress through a course: chunks, module quizzes and completion."""

from __future__ import annotations

from dataclasses import dataclass, field

from .course import ModuleDef
from .grading import DEFAULT_MODULE_PASS_MARK


@dataclass
class StudentProgress:
    student_id: str
    course_key: str  # vendor and exam, e.g. "aws:SAA-C03"
    completed_chunks: set[str] = field(default_factory=set)
    skipped_chunks: set[str] = field(default_factory=set)
    quiz_scores: dict[str, list[float]] = field(default_factory=dict)  # module_id -> attempts
    marked_complete: set[str] = field(default_factory=set)  # student chose to move on

    def complete_chunk(self, chunk_id: str) -> None:
        self.completed_chunks.add(chunk_id)
        self.skipped_chunks.discard(chunk_id)

    def skip_chunk(self, chunk_id: str) -> None:
        if chunk_id not in self.completed_chunks:
            self.skipped_chunks.add(chunk_id)

    def record_quiz(self, module_id: str, score_pct: float) -> None:
        self.quiz_scores.setdefault(module_id, []).append(score_pct)

    def mark_module_complete(self, module_id: str) -> None:
        """Student opts to move on without reaching the pass mark."""
        self.marked_complete.add(module_id)

    def module_complete(self, module: ModuleDef, pass_mark: float = DEFAULT_MODULE_PASS_MARK) -> bool:
        attempts = self.quiz_scores.get(module.module_id, [])
        passed = bool(attempts) and max(attempts) >= pass_mark
        return passed or module.module_id in self.marked_complete

    def next_module(self, modules: tuple[ModuleDef, ...]) -> ModuleDef | None:
        for m in modules:
            if not self.module_complete(m):
                return m
        return None

    def progress_pct(self, modules: tuple[ModuleDef, ...]) -> float:
        if not modules:
            return 0.0
        done = sum(self.module_complete(m) for m in modules)
        return 100.0 * done / len(modules)

    def chunk_progress(self, modules: tuple[ModuleDef, ...]) -> tuple[int, int]:
        """(chunks completed, total chunks) across the course."""
        total = sum(len(m.chunks) for m in modules)
        done = sum(1 for m in modules for c in m.chunks if c.chunk_id in self.completed_chunks)
        return done, total
