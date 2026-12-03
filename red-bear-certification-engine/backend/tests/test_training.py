from types import SimpleNamespace

import pytest

from catalogue.models import Exam, ExamStatus
from catalogue.training import (
    CourseGenerationError,
    TrainingStatus,
    derive_status,
    generate_course,
    objectives_hash,
    uncovered_objectives,
)

EXAM = Exam(
    vendor_id="aws",
    code="SAA-C03",
    title="Solutions Architect",
    objectives=("Design secure VPCs", "Choose storage tiers", "Plan for cost"),
)


def submission(lessons, call_id="t1"):
    return SimpleNamespace(
        stop_reason="tool_use",
        content=[SimpleNamespace(type="tool_use", id=call_id, name="submit_course",
                                 input={"modules": [{"title": "M1", "lessons": lessons}]})],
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


# --- status derivation -----------------------------------------------------

def _course(exam):
    from catalogue.training import Course
    return Course("aws", exam.code, objectives_hash(exam), (), "now")


def test_no_course_is_not_available():
    assert derive_status(EXAM, None) == TrainingStatus.NOT_AVAILABLE


def test_matching_course_is_available():
    assert derive_status(EXAM, _course(EXAM)) == TrainingStatus.AVAILABLE


def test_changed_objectives_make_course_pending_refresh():
    course = _course(EXAM)
    updated = Exam("aws", EXAM.code, EXAM.title, objectives=EXAM.objectives + ("New topic",))
    assert derive_status(updated, course) == TrainingStatus.PENDING_REFRESH


def test_retired_exam_is_retired_even_with_course():
    retired = Exam("aws", EXAM.code, EXAM.title, status=ExamStatus.RETIRED, objectives=EXAM.objectives)
    assert derive_status(retired, _course(EXAM)) == TrainingStatus.RETIRED
    assert derive_status(retired, None) == TrainingStatus.RETIRED


def test_title_change_alone_does_not_make_course_pending():
    course = _course(EXAM)
    renamed = Exam("aws", EXAM.code, "Renamed", objectives=EXAM.objectives)
    assert derive_status(renamed, course) == TrainingStatus.AVAILABLE


# --- generation ------------------------------------------------------------

def test_generate_accepts_full_coverage_first_time():
    client = FakeClient([submission([
        {"title": "VPC design", "body": "...", "objective_numbers": [1]},
        {"title": "Storage", "body": "...", "objective_numbers": [2, 3]},
    ])])
    course = generate_course(client, EXAM)
    assert uncovered_objectives(EXAM, course) == []
    assert course.objectives_hash == objectives_hash(EXAM)
    call = client.messages.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["thinking"] == {"type": "adaptive"}
    assert call["tools"][0]["strict"] is True


def test_generate_revises_when_objectives_uncovered():
    client = FakeClient([
        submission([{"title": "A", "body": "...", "objective_numbers": [1]}], call_id="t1"),
        submission([
            {"title": "A", "body": "...", "objective_numbers": [1, 2]},
            {"title": "B", "body": "...", "objective_numbers": [3]},
        ], call_id="t2"),
    ])
    course = generate_course(client, EXAM)
    assert uncovered_objectives(EXAM, course) == []
    second_call = client.messages.calls[1]["messages"]
    feedback = second_call[-1]["content"][0]
    assert feedback["type"] == "tool_result"
    assert feedback["tool_use_id"] == "t1"
    assert feedback["is_error"] is True
    assert "[2, 3]" in feedback["content"]


def test_generate_gives_up_after_max_rounds():
    gap = [submission([{"title": "A", "body": "...", "objective_numbers": [1]}], call_id=f"t{i}")
           for i in range(3)]
    with pytest.raises(CourseGenerationError, match="still uncovered"):
        generate_course(FakeClient(gap), EXAM, max_rounds=3)


def test_generate_stops_on_refusal():
    client = FakeClient([SimpleNamespace(stop_reason="refusal", content=[])])
    with pytest.raises(CourseGenerationError, match="declined"):
        generate_course(client, EXAM)


def test_out_of_range_objective_numbers_do_not_count_as_coverage():
    client = FakeClient([
        submission([{"title": "A", "body": "...", "objective_numbers": [1, 2, 3, 99]}]),
    ])
    course = generate_course(client, EXAM)
    assert course.modules[0].lessons[0].objective_numbers == (1, 2, 3)


def test_exam_without_objectives_is_rejected():
    empty = Exam("aws", "X", "X")
    with pytest.raises(CourseGenerationError):
        generate_course(FakeClient([]), empty)


def test_course_round_trips_through_store():
    from catalogue.storage import InMemoryCatalogueStore
    from catalogue.training import course_from_dict, course_to_dict

    client = FakeClient([submission([
        {"title": "A", "body": "x", "objective_numbers": [1, 2, 3]},
    ])])
    course = generate_course(client, EXAM)
    assert course_from_dict(course_to_dict(course)) == course

    store = InMemoryCatalogueStore()
    assert store.load_course("aws", EXAM.code) is None
    store.save_course(course)
    assert store.load_course("aws", EXAM.code) == course
