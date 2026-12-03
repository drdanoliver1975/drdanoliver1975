from datetime import date

from certificates.service import CertificateService
from certificates.pricing import Plan
from certificates.table_store import TableCertificateStore
from certificates.verify_api import PUBLIC_FIELDS, lookup, normalise_id


class FakeEntityError(Exception):
    pass


FakeEntityError.__name__ = "ResourceNotFoundError"


class FakeTable:
    def __init__(self):
        self.rows = {}

    def get_entity(self, partition_key, row_key):
        if (partition_key, row_key) not in self.rows:
            raise FakeEntityError(row_key)
        return dict(self.rows[(partition_key, row_key)])

    def upsert_entity(self, entity):
        self.rows[(entity["PartitionKey"], entity["RowKey"])] = dict(entity)

    def query_entities(self, query_filter):
        return [dict(e) for (pk, _), e in self.rows.items() if f"PartitionKey eq '{pk}'" == query_filter]


class NullGateway:
    def create_checkout(self, *a, **k):
        raise AssertionError("not used in verification")


def issued(store):
    svc = CertificateService(store, NullGateway(), "https://redbearai.net")
    return svc.issue(student_id="s1", student_name="Ada Learner", course_title="Sample Cloud Associate",
                     full_exam_scores=[80, 80, 80], plan=Plan.ANNUAL, today=date(2026, 12, 3))


def test_table_store_round_trip_and_scan():
    store = TableCertificateStore(FakeTable())
    rec = issued(store)
    assert store.get(rec["certificate_id"])["student_name"] == "Ada Learner"
    assert store.get("aaaaaaaaaaaaaaaa") is None
    assert len(store.scan()) == 1


def test_lookup_returns_only_public_fields():
    store = TableCertificateStore(FakeTable())
    rec = issued(store)
    status, body = lookup(store, rec["certificate_id"])
    assert status == 200
    assert set(body) == set(PUBLIC_FIELDS) | {"issued_by", "valid"}
    assert body["student_name"] == "Ada Learner" and body["course_title"] == "Sample Cloud Associate"
    assert body["completed_on"] == "2026-12-03" and body["valid"] is True
    assert "student_id" not in body and "price_cents" not in body and "paid" not in body


def test_lookup_accepts_spaces_and_rejects_bad_format_and_unknown():
    store = TableCertificateStore(FakeTable())
    rec = issued(store)
    spaced = " ".join([rec["certificate_id"][:8], rec["certificate_id"][8:]])
    assert lookup(store, spaced)[0] == 200
    assert lookup(store, "not valid!")[0] == 400
    assert lookup(store, None)[0] == 400
    status, body = lookup(store, "aaaaaaaaaaaaaaaa")
    assert status == 404 and body == {"valid": False, "message": "No certificate matches this number."}


def test_normalise_id():
    assert normalise_id("  ab cd ") == "abcd"
