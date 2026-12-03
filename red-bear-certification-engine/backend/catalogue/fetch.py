"""Polite HTTP fetching: identifies the bot, honours robots.txt, has timeouts."""

from __future__ import annotations

import urllib.request
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

# Generic bot name. Add a contact URL here once one exists for the project.
USER_AGENT = "RedBearCatalogueBot/1.0"


class DisallowedByRobots(Exception):
    pass


def _robots_allows(url: str) -> bool:
    robots_url = urljoin(f"{urlsplit(url).scheme}://{urlsplit(url).netloc}", "/robots.txt")
    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        parser.read()
    except Exception:
        # Unreachable robots.txt: treat as no restriction, the usual convention.
        return True
    return parser.can_fetch(USER_AGENT, url)


def fetch_html(url: str, timeout: float = 30.0) -> str:
    if not _robots_allows(url):
        raise DisallowedByRobots(f"robots.txt disallows {url}")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")
