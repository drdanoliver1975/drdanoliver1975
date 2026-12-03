import pytest

from catalogue.models import Exam
from catalogue.questions import PracticeQuestion
from learning.course import Chunk, ModuleDef, build_modules
from learning.grading import grade_full_exam, grade_quiz, letter_grade, review_facts, suggested_reading
from learning.practice import module_pool, question_key, split_full_exams
from learning.progress import StudentProgress

EXAM = Exam("aws", "SAA-C03", "SA", objectives=("VPC", "Storage", "Cost"))


def q(stem, objs, correct=(0,), options=("A", "B", "C", "D")):
    return PracticeQuestion("aws", "SAA-C03", stem, options, tuple(correct), "why", ("https://d.test",),
                            tuple(objs))


def module(n, chunks=()):
    return ModuleDef(f"SAA-C03-obj{n}", n, f"obj {n}", "ov", tuple(chunks), ("fact",))


# --- course structure -------------------------------------------------------

def test_one_module_per_objective():
    mods = build_modules(EXAM)
    assert [m.objective_number for m in mods] == [1, 2, 3]


def test_chunk_longer_than_15_minutes_is_rejected():
    with pytest.raises(ValueError, match="max is 15"):
        Chunk("c1", "t", 20, "x")


# --- practice pools ---------------------------------------------------------

def test_module_pool_includes_multi_tagged_questions():
    pool = [q("a", [1]), q("b", [1, 2]), q("c", [2])]
    assert [x.stem for x in module_pool(pool, 1)] == ["a", "b"]


def test_full_exams_partition_pool_and_balance_objectives():
    pool = [q(f"s{i}", [1 + (i % 3)]) for i in range(30)]  # 10 per objective
    exams = split_full_exams(pool)
    assert sum(len(e) for e in exams) == 30
    for obj in (1, 2, 3):
        per_exam = [sum(1 for x in e if min(x.objective_numbers) == obj) for e in exams]
        assert sum(per_exam) == 10
        assert max(per_exam) - min(per_exam) <= 1  # as even as possible
    stems = [x.stem for e in exams for x in e]
    assert len(stems) == len(set(stems))


# --- grading ----------------------------------------------------------------

def test_quiz_scores_correct_and_unanswered_as_wrong():
    qs = [q("a", [1], correct=(2,)), q("b", [2], correct=(0,)), q("c", [3], correct=(1,))]
    answers = {question_key(qs[0]): (2,), question_key(qs[1]): (3,)}  # b wrong, c unanswered
    res = grade_quiz(qs, answers)
    assert res.score_pct == pytest.approx(100 / 3)
    assert res.wrong_objectives == (2, 3)


def test_multi_answer_requires_exact_set():
    qs = [q("a", [1], correct=(0, 2))]
    assert grade_quiz(qs, {question_key(qs[0]): (0, 2)}).score_pct == 100
    assert grade_quiz(qs, {question_key(qs[0]): (0,)}).score_pct == 0


def test_letter_grades():
    assert [letter_grade(p) for p in (95, 85, 75, 65, 10)] == ["A", "B", "C", "D", "F"]


def test_full_exam_grades_per_objective_and_pass():
    qs = [q("a", [1], correct=(0,)), q("b", [1], correct=(0,)), q("c", [2], correct=(0,))]
    answers = {question_key(qs[0]): (0,), question_key(qs[1]): (1,), question_key(qs[2]): (0,)}
    res = grade_full_exam(qs, answers, pass_mark=60)
    assert res.per_objective[1] == (50.0, "F")
    assert res.per_objective[2] == (100.0, "A")
    assert res.passed is True


def test_suggested_reading_points_at_wrong_objectives():
    mods = (module(1, [Chunk("c1", "t", 10, "x")]), module(2, [Chunk("c2", "t", 5, "y")]))
    qs = [q("a", [2], correct=(0,))]
    quiz = grade_quiz(qs, {question_key(qs[0]): (1,)})
    assert suggested_reading(quiz, mods) == ["c2"]


def test_review_facts_for_objectives():
    mods = (module(1), module(2))
    assert review_facts(mods, (2,)) == ["fact"]


# --- progress ---------------------------------------------------------------

def test_module_completes_on_passing_attempt_or_opt_out():
    m = module(1)
    p = StudentProgress("s1", "aws:SAA-C03")
    assert not p.module_complete(m)
    p.record_quiz(m.module_id, 60)
    assert not p.module_complete(m)
    p.record_quiz(m.module_id, 85)
    assert p.module_complete(m)

    p2 = StudentProgress("s2", "aws:SAA-C03")
    p2.mark_module_complete(m.module_id)
    assert p2.module_complete(m)


def test_next_module_and_progress_percentage():
    mods = (module(1), module(2))
    p = StudentProgress("s1", "aws:SAA-C03")
    assert p.next_module(mods).objective_number == 1
    p.mark_module_complete("SAA-C03-obj1")
    assert p.next_module(mods).objective_number == 2
    assert p.progress_pct(mods) == 50.0


def test_chunk_tracking_and_skip():
    chunks = (Chunk("c1", "t", 5, "x"), Chunk("c2", "t", 5, "y"))
    mods = (ModuleDef("m", 1, "o", "ov", chunks),)
    p = StudentProgress("s1", "aws:SAA-C03")
    p.complete_chunk("c1")
    p.skip_chunk("c2")
    assert p.chunk_progress(mods) == (1, 2)
    p.complete_chunk("c2")
    assert "c2" not in p.skipped_chunks
