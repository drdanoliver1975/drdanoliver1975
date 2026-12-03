"""Generate training content for one module from the vendor's own documentation.

Claude researches only the vendor's documentation (web search restricted to the
vendor's domains), then writes 15-minute chunks plus the module's key facts.
Every chunk must cite the documentation it is based on, and must include an
analogy and a real-world example. The content teaches concepts and principles,
not exam tactics or question patterns.

Generated content is a draft. A human reviewer approves it before students see it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from catalogue.models import Exam
from catalogue.training import MODEL

from .course import MAX_CHUNK_MINUTES, Chunk, ModuleDef

SUBMIT_TOOL = "submit_module_content"

CONTENT_SYSTEM_PROMPT = """You write training content that helps a student understand a technology.
Rules:
- Base every statement on the vendor's official documentation. Use web_search only;
  it is restricted to the vendor's domains. Cite the page URL for each chunk.
- Teach the core concepts and the principles a candidate must understand to answer
  questions about this objective. Explain how the technology works.
- For each chunk give one analogy that explains how the technology works, and one
  real-world example of how it is used.
- Do NOT include exam tips, test-taking strategies, question patterns, or any content
  that is not in the documentation. Do not reproduce any real exam question.
- Each chunk must take 15 minutes or less to study.
- Give 3 to 8 key facts or principles the student must know for this objective.
When the content is complete, call submit_module_content."""

_CONTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "chunks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "minutes": {"type": "integer"},
                    "text": {"type": "string"},
                    "analogy": {"type": "string"},
                    "real_world_example": {"type": "string"},
                    "sources": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "minutes", "text", "analogy", "real_world_example", "sources"],
                "additionalProperties": False,
            },
        },
        "key_facts": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["chunks", "key_facts"],
    "additionalProperties": False,
}

SUBMIT_CONTENT_TOOL = {
    "name": SUBMIT_TOOL,
    "description": "Submit the module's chunks and key facts.",
    "input_schema": _CONTENT_SCHEMA,
    "strict": True,
}


class ContentError(Exception):
    pass


def web_search_tool(domains: list[str]) -> dict[str, Any]:
    return {
        "type": "web_search_20260209",
        "name": "web_search",
        "max_uses": 8,
        "allowed_domains": domains,
    }


def chunk_problems(chunk: dict[str, Any]) -> list[str]:
    problems = []
    if not 1 <= chunk["minutes"] <= MAX_CHUNK_MINUTES:
        problems.append(f"'{chunk['title']}' is {chunk['minutes']} minutes; max is {MAX_CHUNK_MINUTES}")
    if not chunk["sources"]:
        problems.append(f"'{chunk['title']}' cites no vendor documentation")
    if not chunk["analogy"].strip():
        problems.append(f"'{chunk['title']}' has no analogy")
    if not chunk["real_world_example"].strip():
        problems.append(f"'{chunk['title']}' has no real-world example")
    return problems


def generate_module_content(client: Any, exam: Exam, module: ModuleDef,
                            vendor_domains: list[str], max_rounds: int = 3) -> ModuleDef:
    """Return the module with generated chunks and key facts (draft, pending human review)."""
    if not vendor_domains:
        raise ContentError("vendor documentation domains are required")

    messages: list[dict[str, Any]] = [{
        "role": "user",
        "content": (f"Exam: {exam.title} ({exam.vendor_id} {exam.code})\n"
                    f"Objective {module.objective_number}: {module.objective_text}\n"
                    f"Vendor documentation domains: {', '.join(vendor_domains)}\n"
                    "Write the training chunks and key facts for this objective."),
    }]
    last_problems: list[str] = []

    for _ in range(max_rounds):
        response = client.messages.create(
            model=MODEL,
            max_tokens=32000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=CONTENT_SYSTEM_PROMPT,
            tools=[web_search_tool(vendor_domains), SUBMIT_CONTENT_TOOL],
            messages=messages,
        )
        if response.stop_reason == "refusal":
            raise ContentError(f"model declined to write content for {module.module_id}")
        if response.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": response.content})
            continue

        submissions = [b for b in response.content if b.type == "tool_use" and b.name == SUBMIT_TOOL]
        if not submissions:
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": f"Call {SUBMIT_TOOL} with the content."})
            continue

        block = submissions[0]
        data = block.input
        problems = [p for c in data["chunks"] for p in chunk_problems(c)]
        if not data["key_facts"]:
            problems.append("no key facts given")
        if not data["chunks"]:
            problems.append("no chunks given")
        last_problems = problems

        if not problems:
            chunks = tuple(
                Chunk(
                    chunk_id=f"{module.module_id}-c{i}",
                    title=c["title"],
                    minutes=c["minutes"],
                    text=c["text"],
                    analogy=c["analogy"],
                    real_world_example=c["real_world_example"],
                    sources=tuple(c["sources"]),
                )
                for i, c in enumerate(data["chunks"], start=1)
            )
            return replace(module, chunks=chunks, key_facts=tuple(data["key_facts"]))

        messages.append({"role": "assistant", "content": response.content})
        messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": block.id,
                "is_error": True,
                "content": "Rejected: " + "; ".join(problems) + ". Fix these and resubmit the whole module.",
            }],
        })

    raise ContentError(f"{module.module_id}: content still invalid after {max_rounds} rounds: {last_problems}")
