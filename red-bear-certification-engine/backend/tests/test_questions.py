from types import SimpleNamespace

import pytest

from catalogue.models import Exam
from catalogue.questions import QuestionError, draft_questions, pool_cap, validate_question

EXAM = Exam("aws", "SAA-C03", "Solutions Architect", objectives=("VPC design", "Storage", "Cost"))


def good(**kw):
    q = {
        "stem": "Which option isolates a private subnet?",
        "options": ["A", "B", "C", "D"],
        "correct_indexes": [2],
        "rationale": "Because C.",
        "source_urls": ["https://docs.example.test/vpc"],
        "objective_numbers": [1],
    }
    q.update(kw)
    return q


def response(questions, call_id="t1"):
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[SimpleNamespace(type="tool_use", id=call_id, name="submit_practice_questions",
                                 input={"questions": questions})],
    )


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


# --- pool cap ----------------------------------------------------------------

def test_pool_cap_is_three_times_questions_per_exam():
    assert pool_cap(65) == 195


def test_pool_cap_requires_known_question_count():
    with pytest.raises(QuestionError, match="unknown"):
        pool_cap(None)


def test_drafting_refuses_to_exceed_cap():
    with pytest.raises(QuestionError, match="cap is 9"):
        draft_questions(FakeClient([]), EXAM, questions_per_exam=3, existing_count=8, count=2)


# --- validation ----------------------------------------------------------------

@pytest.mark.parametrize("change, problem", [
    ({"options": ["A", "B", "C"]}, "four options"),
    ({"correct_indexes": []}, "no correct"),
    ({"correct_indexes": [9]}, "out of range"),
    ({"source_urls": []}, "no documentation"),
    ({"objective_numbers": []}, "not tagged"),
    ({"objective_numbers": [7]}, "objective number out of range"),
])
def test_validation_rejects_bad_questions(change, problem):
    assert problem in validate_question(EXAM, good(**change))


def test_validation_accepts_good_question():
    assert validate_question(EXAM, good()) is None


# --- drafting ------------------------------------------------------------------

def test_drafts_and_tags_questions():
    client = FakeClient([response([good(), good(stem="Second?", objective_numbers=[2, 3])])])
    out = draft_questions(client, EXAM, questions_per_exam=65, existing_count=0, count=2)
    assert [q.stem for q in out] == ["Which option isolates a private subnet?", "Second?"]
    assert out[1].objective_numbers == (2, 3)
    assert out[0].origin == "original_ai_drafted"
    prompt = client.calls[0]["messages"][0]["content"]
    assert "Storage" in prompt


def test_invalid_questions_are_rejected_and_redrafted():
    bad = good(source_urls=[])
    client = FakeClient([response([bad], "t1"), response([good()], "t2")])
    out = draft_questions(client, EXAM, questions_per_exam=65, existing_count=0, count=1)
    assert len(out) == 1
    feedback = client.calls[1]["messages"][-1]["content"][0]
    assert feedback["is_error"] is True
    assert "no documentation source" in feedback["content"]


def test_system_prompt_forbids_reproducing_real_items():
    from catalogue.questions import SYSTEM_PROMPT
    assert "Do not recall, copy, or paraphrase" in SYSTEM_PROMPT


def test_gives_up_when_questions_keep_failing():
    bad = [good(source_urls=[])]
    client = FakeClient([response(bad, f"t{i}") for i in range(3)])
    with pytest.raises(QuestionError, match="passed validation"):
        draft_questions(client, EXAM, questions_per_exam=65, existing_count=0, count=1, max_rounds=3)
