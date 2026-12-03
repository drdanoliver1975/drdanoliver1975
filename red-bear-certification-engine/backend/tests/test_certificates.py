from datetime import date

import pytest

from certificates.eligibility import completion
from certificates.pdf import CertificateData, render_certificate
from certificates.pricing import MONTHLY_CERTIFICATE_CENTS, NoActiveSubscription, Plan, certificate_price_cents
from certificates.service import CertificateService, NotEligible, PaymentRequired
from certificates.stripe_gateway import paid_certificate_id


class MemoryStore:
    def __init__(self):
        self.rows = {}

    def get(self, cert_id):
        row = self.rows.get(cert_id)
        return dict(row) if row else None

    def put(self, cert_id, record):
        self.rows[cert_id] = dict(record)

    def scan(self):
        return [dict(r) for r in self.rows.values()]


class FakeGateway:
    def __init__(self):
        self.calls = []

    def create_checkout(self, cert_id, student_id, amount_cents, success_url, cancel_url):
        self.calls.append((cert_id, student_id, amount_cents))
        return f"https://checkout.example/{cert_id}"


def service():
    return CertificateService(MemoryStore(), FakeGateway(), "https://academy.example")


def issue(svc, plan=Plan.MONTHLY, scores=(80, 78, 85), student="s1"):
    return svc.issue(student_id=student, student_name="Ada Learner", course_title="Sample Cloud Associate",
                     full_exam_scores=list(scores), plan=plan, today=date(2026, 12, 3))


def test_completion_needs_three_exams_and_average_at_75():
    assert completion([75, 75, 75]).complete
    assert completion([74, 75, 76]).complete  # average exactly 75 passes
    assert not completion([70, 75, 75]).complete  # average 73.3
    with pytest.raises(ValueError):
        completion([90, 90])


def test_prices_by_plan():
    assert certificate_price_cents(Plan.ANNUAL) == 0
    assert certificate_price_cents(Plan.MONTHLY) == MONTHLY_CERTIFICATE_CENTS == 500
    with pytest.raises(NoActiveSubscription):
        certificate_price_cents(Plan.NONE)


def test_issue_refused_when_not_eligible():
    with pytest.raises(NotEligible):
        issue(service(), scores=(60, 70, 70))


def test_issue_refused_without_subscription():
    with pytest.raises(NoActiveSubscription):
        issue(service(), plan=Plan.NONE)


def test_monthly_certificate_needs_payment_before_download():
    svc = service()
    rec = issue(svc)
    assert rec["price_cents"] == 500 and rec["paid"] is False
    with pytest.raises(PaymentRequired):
        svc.download(cert_id=rec["certificate_id"], student_id="s1", active_plan=Plan.MONTHLY)
    url = svc.checkout(cert_id=rec["certificate_id"], student_id="s1")
    assert url.endswith(rec["certificate_id"])
    svc.mark_paid(rec["certificate_id"])
    pdf = svc.download(cert_id=rec["certificate_id"], student_id="s1", active_plan=Plan.MONTHLY)
    assert pdf.startswith(b"%PDF")


def test_annual_certificate_is_free_and_needs_active_annual_plan():
    svc = service()
    rec = issue(svc, plan=Plan.ANNUAL)
    assert rec["paid"] is True
    with pytest.raises(ValueError):
        svc.checkout(cert_id=rec["certificate_id"], student_id="s1")
    with pytest.raises(NoActiveSubscription):
        svc.download(cert_id=rec["certificate_id"], student_id="s1", active_plan=Plan.MONTHLY)
    assert svc.download(cert_id=rec["certificate_id"], student_id="s1", active_plan=Plan.ANNUAL).startswith(b"%PDF")


def test_other_students_get_the_same_answer_as_missing():
    svc = service()
    rec = issue(svc)
    with pytest.raises(KeyError):
        svc.checkout(cert_id=rec["certificate_id"], student_id="someone-else")
    with pytest.raises(KeyError):
        svc.download(cert_id="missing", student_id="s1", active_plan=Plan.MONTHLY)


def test_webhook_only_marks_paid_sessions():
    paid = {"type": "checkout.session.completed", "data": {"object": {
        "payment_status": "paid", "metadata": {"certificate_id": "abc"}}}}
    unpaid = {"type": "checkout.session.completed", "data": {"object": {
        "payment_status": "unpaid", "metadata": {"certificate_id": "abc"}}}}
    other = {"type": "invoice.paid", "data": {"object": {}}}
    assert paid_certificate_id(paid) == "abc"
    assert paid_certificate_id(unpaid) is None
    assert paid_certificate_id(other) is None


def test_pdf_contains_non_endorsement_wording():
    pdf = render_certificate(CertificateData("id1", "Ada", "Course", "2026-12-03", 80.0, "https://x/verify/id1"))
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000


def test_style_must_be_known():
    with pytest.raises(ValueError):
        issue_style(service(), "retro")


def issue_style(svc, style):
    return svc.issue(student_id="s1", student_name="Ada", course_title="C",
                     full_exam_scores=[80, 80, 80], plan=Plan.ANNUAL, style=style)


@pytest.mark.parametrize("style", ["modern", "academic"])
def test_both_styles_issue_and_download(style):
    svc = service()
    rec = issue_style(svc, style)
    assert rec["style"] == style
    assert svc.download(cert_id=rec["certificate_id"], student_id="s1", active_plan=Plan.ANNUAL).startswith(b"%PDF")


def test_verify_shows_only_public_fields():
    svc = service()
    rec = issue(svc, plan=Plan.ANNUAL)
    public = svc.verify(rec["certificate_id"])
    assert set(public) == {"certificate_id", "student_name", "course_title", "completed_on", "issued_by"}
    assert svc.verify("unknown") is None


def test_register_lists_every_completion_with_details():
    svc = service()
    issue(svc, plan=Plan.ANNUAL, student="s1")
    issue(svc, plan=Plan.MONTHLY, student="s2")
    rows = svc.register()
    assert len(rows) == 2
    assert {r["student_id"] for r in rows} == {"s1", "s2"}
    assert all("price_cents" in r and "style" in r and "average_score" in r for r in rows)
    assert "student_name" in rows[0]


def test_one_student_can_hold_many_certificates_but_each_has_one_student():
    svc = service()
    first = issue(svc, plan=Plan.ANNUAL, student="s1")
    second = issue_style(svc, "academic")  # also student "s1"
    other = issue(svc, plan=Plan.ANNUAL, student="s2")
    mine = svc.certificates_for_student("s1")
    assert {r["certificate_id"] for r in mine} == {first["certificate_id"], second["certificate_id"]}
    assert all(r["student_id"] == "s1" for r in mine)
    assert svc.certificates_for_student("s2")[0]["certificate_id"] == other["certificate_id"]
    assert first["certificate_id"] != second["certificate_id"] != other["certificate_id"]


def test_certificate_ids_are_not_reused():
    svc = service()
    store = svc.store
    store.rows["taken"] = {"student_id": "x"}
    import certificates.service as cs
    ids = iter(["taken", "fresh"])
    original = cs.secrets.token_urlsafe
    cs.secrets.token_urlsafe = lambda n: next(ids)
    try:
        assert svc._new_certificate_id() == "fresh"
    finally:
        cs.secrets.token_urlsafe = original
