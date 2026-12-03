"""Public lookup behind redbearai.net/verify: certificate number in, public details out.

Only the fields an employer needs are returned. A malformed or unknown number gets
a generic answer, so the lookup cannot be used to confirm whether a record exists
beyond the number itself.
"""

from __future__ import annotations

import re
from typing import Any

# token_urlsafe(12) gives 16 characters from A-Z, a-z, 0-9, "-" and "_".
CERT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{16}$")

PUBLIC_FIELDS = ("certificate_id", "student_name", "course_title", "completed_on")
ISSUER = "Red Bear AI Digital Academy"


def normalise_id(raw: str | None) -> str:
    """Trim spaces and the dashes people sometimes add when copying a number."""
    return (raw or "").strip().replace(" ", "")


def lookup(store: Any, raw_id: str | None) -> tuple[int, dict[str, Any]]:
    cert_id = normalise_id(raw_id)
    if not CERT_ID_PATTERN.match(cert_id):
        return 400, {"valid": False, "message": "Enter the certificate number exactly as printed."}
    record = store.get(cert_id)
    if record is None:
        return 404, {"valid": False, "message": "No certificate matches this number."}
    body = {k: record[k] for k in PUBLIC_FIELDS}
    body.update({"issued_by": ISSUER, "valid": True})
    return 200, body
