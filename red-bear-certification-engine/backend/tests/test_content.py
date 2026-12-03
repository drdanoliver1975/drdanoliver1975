from types import SimpleNamespace

import pytest

from catalogue.models import Exam
from learning.content import ContentError, chunk_problems, generate_module_content, web_search_tool
from learning.course import build_modules

EXAM = Exam("aws", "SAA-C03", "Solutions Architect", objectives=("Design VPC networks",))
MODULE = build_modules(EXAM)[0]
DOMAINS = ["docs.aws.amazon.com"]


def chunk(**kw):
    c = {
        "title": "Subnets",
        "minutes": 12,
        "text": "A subnet is a range of IP addresses inside a VPC.",
        "analogy": "Like floors in a building, each with its own address range.",
        "real_world_example": "A web tier in a public subnet, a database in a private one.",
        "sources": ["https://docs.aws.amazon.com/vpc/latest/userguide/configure-subnets.html"],
    }
    c.update(kw)
    return c


def submission(chunks, facts=("Subnets live in one availability zone",), call_id="t1"):
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[SimpleNamespace(type="tool_use", id=call_id, name="submit_module_content",
                                 input={"chunks": chunks, "key_facts": list(facts)})],
    )


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def test_generates_chunks_with_sources_analogies_and_examples():
    client = FakeClient([submission([chunk()])])
    module = generate_module_content(client, EXAM, MODULE, DOMAINS)
    assert len(module.chunks) == 1
    c = module.chunks[0]
    assert c.chunk_id == f"{MODULE.module_id}-c1"
    assert c.sources and c.analogy and c.real_world_example
    assert module.key_facts == ("Subnets live in one availability zone",)


def test_web_search_is_restricted_to_vendor_domains():
    client = FakeClient([submission([chunk()])])
    generate_module_content(client, EXAM, MODULE, DOMAINS)
    tools = client.calls[0]["tools"]
    search = next(t for t in tools if t.get("name") == "web_search")
    assert search["allowed_domains"] == DOMAINS
    assert web_search_tool(DOMAINS)["allowed_domains"] == DOMAINS


def test_prompt_forbids_exam_tactics_and_real_questions():
    from learning.content import CONTENT_SYSTEM_PROMPT
    assert "Do NOT include exam tips" in CONTENT_SYSTEM_PROMPT
    assert "Do not reproduce any real exam question" in CONTENT_SYSTEM_PROMPT


def test_rejects_chunk_without_source_and_asks_for_fix():
    bad = chunk(sources=[])
    client = FakeClient([submission([bad], call_id="t1"), submission([chunk()], call_id="t2")])
    module = generate_module_content(client, EXAM, MODULE, DOMAINS)
    assert module.chunks
    feedback = client.calls[1]["messages"][-1]["content"][0]
    assert feedback["is_error"] is True and "cites no vendor documentation" in feedback["content"]


@pytest.mark.parametrize("change, problem", [
    ({"minutes": 20}, "max is 15"),
    ({"analogy": " "}, "no analogy"),
    ({"real_world_example": ""}, "no real-world example"),
])
def test_chunk_problems_detected(change, problem):
    assert any(problem in p for p in chunk_problems(chunk(**change)))


def test_gives_up_after_rounds_with_invalid_content():
    bad = [submission([chunk(sources=[])], call_id=f"t{i}") for i in range(3)]
    with pytest.raises(ContentError, match="still invalid"):
        generate_module_content(FakeClient(bad), EXAM, MODULE, DOMAINS, max_rounds=3)


def test_requires_vendor_domains():
    with pytest.raises(ContentError, match="domains"):
        generate_module_content(FakeClient([]), EXAM, MODULE, [])


def test_refusal_raises():
    client = FakeClient([SimpleNamespace(stop_reason="refusal", content=[])])
    with pytest.raises(ContentError, match="declined"):
        generate_module_content(client, EXAM, MODULE, DOMAINS)
