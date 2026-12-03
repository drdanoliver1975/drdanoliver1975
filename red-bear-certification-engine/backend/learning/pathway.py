"""Learning pathway: the order students take modules in, and what each one depends on.

Claude proposes the order and prerequisites from the exam's objectives and the
module overviews. The result is checked: every module appears exactly once,
prerequisites name real modules, and the dependencies contain no cycles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from catalogue.models import Exam
from catalogue.training import MODEL

from .course import ModuleDef

SUBMIT_TOOL = "submit_learning_pathway"

PATHWAY_SYSTEM_PROMPT = """You sequence a certification training course.
Given the exam and its modules, order the modules so each builds on the ones before it.
For each module, list the module_ids it depends on (prerequisites) and a one-sentence
rationale. Base the order on how the technology's concepts depend on each other, not on
exam tactics. Every module must appear exactly once. Call submit_learning_pathway when done."""

_PATHWAY_SCHEMA = {
    "type": "object",
    "properties": {
        "steps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "module_id": {"type": "string"},
                    "prerequisites": {"type": "array", "items": {"type": "string"}},
                    "rationale": {"type": "string"},
                },
                "required": ["module_id", "prerequisites", "rationale"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["steps"],
    "additionalProperties": False,
}

SUBMIT_PATHWAY_TOOL = {
    "name": SUBMIT_TOOL,
    "description": "Submit the ordered learning pathway.",
    "input_schema": _PATHWAY_SCHEMA,
    "strict": True,
}


class PathwayError(Exception):
    pass


@dataclass(frozen=True)
class PathwayStep:
    position: int
    module_id: str
    prerequisites: tuple[str, ...]
    rationale: str


def pathway_problems(module_ids: list[str], steps: list[dict[str, Any]]) -> list[str]:
    problems = []
    ids = [s["module_id"] for s in steps]
    known = set(module_ids)
    if sorted(ids) != sorted(module_ids):
        missing = sorted(known - set(ids))
        extra = sorted(set(ids) - known)
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if missing:
            problems.append(f"modules missing from pathway: {missing}")
        if extra:
            problems.append(f"unknown modules in pathway: {extra}")
        if dupes:
            problems.append(f"modules appear more than once: {dupes}")
    for s in steps:
        for p in s["prerequisites"]:
            if p not in known:
                problems.append(f"{s['module_id']} depends on unknown module {p}")
            if p == s["module_id"]:
                problems.append(f"{s['module_id']} depends on itself")
    if not problems and _has_cycle({s["module_id"]: s["prerequisites"] for s in steps}):
        problems.append("prerequisites contain a cycle")
    return problems


def _has_cycle(deps: dict[str, list[str]]) -> bool:
    state: dict[str, int] = {}  # 0 = visiting, 1 = done

    def visit(node: str) -> bool:
        if state.get(node) == 0:
            return True
        if state.get(node) == 1:
            return False
        state[node] = 0
        if any(visit(p) for p in deps.get(node, [])):
            return True
        state[node] = 1
        return False

    return any(visit(n) for n in deps)


def generate_pathway(client: Any, exam: Exam, modules: tuple[ModuleDef, ...],
                     max_rounds: int = 3) -> tuple[PathwayStep, ...]:
    if not modules:
        raise PathwayError("no modules to sequence")
    module_ids = [m.module_id for m in modules]
    listing = "\n".join(f"- {m.module_id}: {m.objective_text}" for m in modules)

    messages: list[dict[str, Any]] = [{
        "role": "user",
        "content": f"Exam: {exam.title} ({exam.vendor_id} {exam.code})\nModules:\n{listing}",
    }]
    last: list[str] = []

    for _ in range(max_rounds):
        response = client.messages.create(
            model=MODEL,
            max_tokens=8000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=PATHWAY_SYSTEM_PROMPT,
            tools=[SUBMIT_PATHWAY_TOOL],
            messages=messages,
        )
        if response.stop_reason == "refusal":
            raise PathwayError(f"model declined to sequence {exam.code}")

        submissions = [b for b in response.content if b.type == "tool_use" and b.name == SUBMIT_TOOL]
        if not submissions:
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": f"Call {SUBMIT_TOOL} with the pathway."})
            continue

        block = submissions[0]
        last = pathway_problems(module_ids, block.input["steps"])
        if not last:
            return tuple(
                PathwayStep(position=i, module_id=s["module_id"],
                            prerequisites=tuple(s["prerequisites"]), rationale=s["rationale"])
                for i, s in enumerate(block.input["steps"], start=1)
            )

        messages.append({"role": "assistant", "content": response.content})
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": block.id,
                "is_error": True,
                "content": "Rejected: " + "; ".join(last) + ". Resubmit the full pathway.",
            }],
        })

    raise PathwayError(f"{exam.code}: pathway still invalid after {max_rounds} rounds: {last}")
