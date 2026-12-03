"""Vendors to track.

catalogue_url is left as None for every vendor until its certification
catalogue page has been confirmed. Vendors with no URL are reported as
"skipped" in each run rather than failing silently.

Each vendor also needs a parser registered under its vendor_id in
parsers.py before its runs will store anything.
"""

from .models import VendorSource

VENDORS: list[VendorSource] = [
    VendorSource("microsoft", "Microsoft", None),
    VendorSource("aws", "Amazon Web Services", None),
    VendorSource("google", "Google Cloud", None),
    VendorSource("cisco", "Cisco", None),
    VendorSource("iseb", "ISEB", None),
    VendorSource("isaca", "ISACA", None),
    VendorSource("anthropic", "Anthropic", None),
    VendorSource("openai", "OpenAI", None),
    VendorSource("togaf", "The Open Group (TOGAF)", None),
    VendorSource("python-institute", "Python Institute", None),
]
