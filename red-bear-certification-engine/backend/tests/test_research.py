from types import SimpleNamespace

import pytest

from catalogue.research import ResearchError, create_course, research_exam

PROFILE = {
    "title": "Solutions Architect - Associate",
    "exam_code": "SAA-C03",
    "total_questions": 65,
    "duration_minutes": 130,
    "passing_score": "720 out of 1000",
    "objectives": ["Design secure architectures", "Design cost-optimised storage"],
    "sources": ["https://aws.amazon.com/certification/"],
}


def profile_call(data=PROFILE, call_id="p1"):
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[SimpleNamespace(type="tool_use", id=call_id, name="submit_exam_profile", input=data)],
    )


def course_call(call_id="c1"):
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[SimpleNamespace(type="tool_use", id=call_id, name="submit_course", input={
            "modules": [{"title": "M", "lessons": [
                {"title": "L", "body": "x", "objective_numbers": [1, 2]},
            ]}],
        })],
    )


class FakeMessages:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


class FakeClient:
    def __init__(self, responses):
        self.messages = FakeMessages(responses)


def test_research_returns_profile_with_totals_and_objectives():
    client = FakeClient([profile_call()])
    profile = research_exam(client, "aws", "AWS", "Solutions Architect Associate")
    assert profile.exam_code == "SAA-C03"
    assert profile.total_questions == 65
    assert profile.duration_minutes == 130
    assert profile.passing_score == "720 out of 1000"
    assert profile.objectives[0] == "Design secure architectures"
    assert profile.sources == ("https://aws.amazon.com/certification/",)


def test_research_offers_web_search_tool():
    client = FakeClient([profile_call()])
    research_exam(client, "aws", "AWS", "SAA")
    tools = client.messages.calls[0]["tools"]
    assert any(t.get("name") == "web_search" for t in tools)


def test_pause_turn_is_resumed_with_assistant_content():
    paused = SimpleNamespace(stop_reason="pause_turn", content=[SimpleNamespace(type="text", text="...")])
    client = FakeClient([paused, profile_call()])
    research_exam(client, "aws", "AWS", "SAA")
    assert len(client.messages.calls) == 2
    assert client.messages.calls[1]["messages"][-1]["role"] == "assistant"


def test_missing_objectives_are_sent_back_for_research():
    empty = dict(PROFILE, objectives=[])
    client = FakeClient([profile_call(empty, "p1"), profile_call(PROFILE, "p2")])
    profile = research_exam(client, "aws", "AWS", "SAA")
    assert profile.objectives
    feedback = client.messages.calls[1]["messages"][-1]["content"][0]
    assert feedback["is_error"] is True and feedback["tool_use_id"] == "p1"


def test_research_gives_up_after_max_rounds():
    paused = SimpleNamespace(stop_reason="pause_turn", content=[])
    with pytest.raises(ResearchError):
        research_exam(FakeClient([paused] * 4), "aws", "AWS", "SAA", max_rounds=4)


def test_create_course_researches_then_generates_from_profile():
    client = FakeClient([profile_call(), course_call()])
    profile, course = create_course(client, "aws", "AWS", "Solutions Architect Associate")
    assert profile.exam_code == "SAA-C03"
    assert course.exam_code == "SAA-C03"
    assert course.vendor_id == "aws"
    # The drafting call must be given the researched objectives.
    drafting_prompt = client.messages.calls[1]["messages"][0]["content"]
    assert "Design secure architectures" in drafting_prompt
    assert "Design cost-optimised storage" in drafting_prompt
