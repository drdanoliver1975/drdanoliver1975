from datetime import datetime, timezone

from catalogue.diff import diff_exams
from catalogue.models import ChangeType, Exam, ExamStatus
from catalogue.refresh import run_refresh
from catalogue.models import VendorSource
from catalogue.storage import InMemoryCatalogueStore

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def exam(code, title="T", **kw):
    return Exam(vendor_id="v", code=code, title=title, **kw)


def types(changes):
    return sorted((c.exam_code, c.change_type.value) for c in changes)


def test_new_exam_is_flagged():
    changes, missing = diff_exams({}, {"A": exam("A")}, {})
    assert types(changes) == [("A", "new_exam")]
    assert missing == {}


def test_title_or_objectives_change_is_flagged():
    prev = {"A": exam("A", objectives=("x",))}
    cur = {"A": exam("A", title="T2", objectives=("x", "y"))}
    changes, _ = diff_exams(prev, cur, {})
    assert types(changes) == [("A", "exam_updated")]


def test_unchanged_exam_produces_no_change():
    prev = {"A": exam("A", objectives=("x",))}
    changes, missing = diff_exams(prev, {"A": exam("A", objectives=("x",))}, {})
    assert changes == [] and missing == {}


def test_retiring_status_flags_announcement():
    prev = {"A": exam("A")}
    cur = {"A": exam("A", status=ExamStatus.RETIRING, retirement_date="2027-06-30")}
    changes, _ = diff_exams(prev, cur, {})
    kinds = [c.change_type for c in changes]
    assert kinds.count(ChangeType.RETIREMENT_ANNOUNCED) == 2  # status + date


def test_exam_removed_is_not_retired_on_first_miss():
    prev = {"A": exam("A")}
    changes, missing = diff_exams(prev, {"B": exam("B")}, {})
    assert ("A", "exam_retired") not in types(changes)
    assert missing == {"A": 1}


def test_exam_removed_for_two_runs_is_flagged_retired():
    prev = {"A": exam("A")}
    changes, missing = diff_exams(prev, {"B": exam("B")}, {"A": 1})
    assert ("A", "exam_retired") in types(changes)
    assert missing == {"A": 2}


def test_empty_scrape_never_marks_removals():
    prev = {"A": exam("A")}
    changes, missing = diff_exams(prev, {}, {"A": 5})
    assert changes == [] and missing == {}


def test_reappearing_exam_resets_missing_counter():
    prev = {"A": exam("A")}
    _, missing = diff_exams(prev, {"A": exam("A")}, {"A": 1})
    assert missing == {}


class FixedParser:
    def __init__(self, exams):
        self.exams = exams

    def __call__(self, vendor_id, html):
        return self.exams


SOURCE = VendorSource("v", "Vendor", "https://example.test/catalogue")


def test_run_refresh_stores_and_flags_new_exam():
    store = InMemoryCatalogueStore()
    results = run_refresh(
        [SOURCE], lambda url: "<html/>", {"v": FixedParser([exam("A")])}, store, NOW
    )
    assert results[0].status == "ok" and results[0].changes == 1
    assert [f["change_type"] for f in store.list_flags("v")] == ["new_exam"]
    assert "A" in store.load_exams("v")


def test_run_refresh_skips_unconfigured_vendor():
    store = InMemoryCatalogueStore()
    results = run_refresh([VendorSource("v", "Vendor", None)], lambda u: "", {}, store, NOW)
    assert results[0].status == "skipped"


def test_run_refresh_reports_missing_parser_without_storing():
    store = InMemoryCatalogueStore()
    results = run_refresh([SOURCE], lambda u: "", {}, store, NOW)
    assert results[0].status == "error" and "no parser" in results[0].message
    assert store.load_exams("v") == {}


def test_run_refresh_isolates_fetch_failure_per_vendor():
    def boom(url):
        raise OSError("network down")

    other = VendorSource("w", "Other", "https://example.test/w")
    store = InMemoryCatalogueStore()
    results = run_refresh(
        [SOURCE, other], boom, {"v": FixedParser([exam("A")]), "w": FixedParser([exam("B")])}, store, NOW
    )
    assert [r.status for r in results] == ["error", "error"]
    assert "network down" in results[0].message
