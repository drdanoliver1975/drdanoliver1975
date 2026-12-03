from types import SimpleNamespace

import pytest

from catalogue.models import Exam
from learning.course import build_modules
from learning.pathway import PathwayError, generate_pathway, pathway_problems

EXAM = Exam("aws", "SAA-C03", "SA", objectives=("VPC", "Storage", "Cost"))
MODULES = build_modules(EXAM)
IDS = [m.module_id for m in MODULES]  # ...-obj1, -obj2, -obj3


def step(mid, prereqs=(), rationale="why"):
    return {"module_id": mid, "prerequisites": list(prereqs), "rationale": rationale}


def submission(steps, call_id="t1"):
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[SimpleNamespace(type="tool_use", id=call_id, name="submit_learning_pathway",
                                 input={"steps": steps})],
    )


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def test_valid_pathway_is_returned_in_order():
    steps = [step(IDS[0]), step(IDS[1], [IDS[0]]), step(IDS[2], [IDS[1]])]
    out = generate_pathway(FakeClient([submission(steps)]), EXAM, MODULES)
    assert [s.module_id for s in out] == IDS
    assert [s.position for s in out] == [1, 2, 3]
    assert out[1].prerequisites == (IDS[0],)


def test_missing_module_is_sent_back():
    bad = [step(IDS[0]), step(IDS[1], [IDS[0]])]
    good = [step(IDS[0]), step(IDS[1], [IDS[0]]), step(IDS[2], [IDS[1]])]
    client = FakeClient([submission(bad, "t1"), submission(good, "t2")])
    generate_pathway(client, EXAM, MODULES)
    feedback = client.calls[1]["messages"][-1]["content"][0]
    assert feedback["is_error"] is True and "missing" in feedback["content"]


def test_cycle_is_detected():
    steps = [step(IDS[0], [IDS[1]]), step(IDS[1], [IDS[0]]), step(IDS[2])]
    assert any("cycle" in p for p in pathway_problems(IDS, steps))


def test_unknown_prerequisite_and_self_dependency_detected():
    steps = [step(IDS[0], ["nope"]), step(IDS[1], [IDS[1]]), step(IDS[2])]
    problems = pathway_problems(IDS, steps)
    assert any("depends on unknown module nope" in p for p in problems)
    assert any("depends on itself" in p for p in problems)


def test_duplicate_module_detected():
    steps = [step(IDS[0]), step(IDS[0]), step(IDS[2])]
    assert any("more than once" in p for p in pathway_problems(IDS, steps))


def test_gives_up_after_rounds():
    bad = [submission([step(IDS[0])], f"t{i}") for i in range(3)]
    with pytest.raises(PathwayError, match="still invalid"):
        generate_pathway(FakeClient(bad), EXAM, MODULES, max_rounds=3)
