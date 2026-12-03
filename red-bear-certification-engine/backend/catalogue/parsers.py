"""Per-vendor parsers: turn a catalogue page's HTML into a list of Exams.

Each vendor page has its own structure, so each vendor gets its own parser
function, registered in PARSERS under its vendor_id. No parsers are written
yet. Until one is registered, that vendor's runs report "no parser registered"
and store nothing.
"""

from .models import Exam

PARSERS: dict[str, object] = {
    # "microsoft": parse_microsoft,
}
