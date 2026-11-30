"""Polite HTTP access shared by every collector.

One request at a time, an honest ``User-Agent``, ``robots.txt`` respected, ``https`` only,
no cookies, and a hard cap on the response size.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

USER_AGENT = "HackalendarioBot/0.1 (+https://github.com/palaciomemoriacodigo/hackalendario)"
ROBOTS_AGENT = "HackalendarioBot"
MAX_BYTES = 5_000_000
TIMEOUT_SECONDS = 30


class FetchError(RuntimeError):
    """The page could not or must not be fetched."""


def _open(url: str, max_bytes: int) -> bytes:
    if urlsplit(url).scheme != "https":
        raise FetchError(f"refusing non-https URL: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
            if urlsplit(response.geturl()).scheme != "https":
                raise FetchError(f"redirected to a non-https URL: {response.geturl()}")
            payload = response.read(max_bytes + 1)
    except urllib.error.URLError as error:
        raise FetchError(f"{url}: {error}") from error
    if len(payload) > max_bytes:
        raise FetchError(f"{url}: response larger than {max_bytes} bytes")
    return payload


def allowed_by_robots(url: str) -> bool:
    """Check the site's ``robots.txt``. A missing file allows; an unreadable one forbids."""
    parts = urlsplit(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        text = _open(robots_url, 500_000).decode("utf-8", errors="replace")
    except FetchError as error:
        return isinstance(error.__cause__, urllib.error.HTTPError) and error.__cause__.code == 404
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    return parser.can_fetch(ROBOTS_AGENT, url)


def polite_get(url: str, *, max_bytes: int = MAX_BYTES) -> bytes:
    """Fetch one page if ``robots.txt`` allows it."""
    if urlsplit(url).scheme != "https":
        raise FetchError(f"refusing non-https URL: {url}")
    if not allowed_by_robots(url):
        raise FetchError(f"{url}: disallowed by robots.txt")
    return _open(url, max_bytes)
