"""HackHQ: a community-curated list of hackathons, published under the MIT licence.

Only the data file of the repository is read. Entries that HackHQ itself took from platforms
whose terms restrict reuse (Devpost, MLH, Luma) are left out, and so is any entry that links
to one of them: what remains are listings added by organizers and contributors.

The file gives the organizer, dates, format, place, prize text and the official site. It does
not give a structured cost or eligibility, so those stay unknown.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from typing import Any, ClassVar
from urllib.parse import urlsplit

from pydantic import ValidationError

from hackalendario.geo import country_code, region_country
from hackalendario.models import Audience, Event, EventFormat, EventType
from hackalendario.sources.base import ParseResult, Source, content_hash, parse_prize

#: Values of HackHQ's own ``source`` field that mean "taken from this platform".
_EXCLUDED_ORIGINS = frozenset({"devpost", "mlh", "luma", "eventbrite"})
#: Hosts of platforms that are not collected (see docs/SOURCES.md).
_EXCLUDED_HOSTS = ("devpost.com", "mlh.io", "mlh.com", "luma.com", "lu.ma", "eventbrite.com")

_FORMATS = {
    "in-person": EventFormat.IN_PERSON,
    "virtual": EventFormat.ONLINE,
    "hybrid": EventFormat.HYBRID,
}
_NO_PLACE = frozenset({"online", "tba", "multiple cities", "various", "remote", ""})
_TRAILING_NOTE = re.compile(r"\s*\((?P<note>[^()]*)\)\s*$")
#: Audience words HackHQ uses in that note, most specific first.
_AUDIENCES = (
    (re.compile(r"\bhigh[ -]school\b", re.I), Audience.HIGH_SCHOOL_STUDENTS),
    (
        re.compile(r"\b(?:college|collegiate|university|undergraduate)\b", re.I),
        Audience.UNIVERSITY_STUDENTS,
    ),
    (re.compile(r"\bstudents?\b", re.I), Audience.STUDENTS),
)


def _clean_title(title: str, fallback: str) -> str:
    """Drop the dates and status notes HackHQ appends: "Name — Feb 12-14, 2027 (Student...)"."""
    name = title.split(" — ", 1)[0]
    name = _TRAILING_NOTE.sub("", name).strip()
    return name or fallback


def _eligibility(title: str) -> dict[str, Any]:
    """Who the event is for, when HackHQ says so: "... (Student Hackathon; Registration Open)".

    Only the first part of the note describes the event; the rest is registration status.
    Nothing is deduced from the name of the event or of its organizer.
    """
    note = _TRAILING_NOTE.search(title)
    if not note:
        return {}
    label = note["note"].split(";", 1)[0].strip()
    for pattern, audience in _AUDIENCES:
        if pattern.search(label):
            return {"audiences": [audience], "note": label}
    return {}


def _day(value: Any, *, end_of_day: bool = False) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    hour, minute, second = (23, 59, 59) if end_of_day else (0, 0, 0)
    return datetime(parsed.year, parsed.month, parsed.day, hour, minute, second, tzinfo=UTC)


def _location(places: list[Any]) -> dict[str, Any]:
    physical = [p for p in places if isinstance(p, str) and p.strip().lower() not in _NO_PLACE]
    if len(physical) != 1:
        return {}
    parts = [part.strip() for part in physical[0].split(",")]
    if len(parts) < 2:
        return {"city": parts[0]}
    country = region_country(parts[-1])
    if country:
        return {"city": ", ".join(parts[:-1]), "region": parts[-1].upper(), "country": country}
    country = country_code(parts[-1])
    if country:
        return {"city": ", ".join(parts[:-1]), "country": country}
    return {"city": physical[0]}


class HackHQSource(Source):
    name: ClassVar[str] = "hackhq"
    url: ClassVar[str] = (
        "https://raw.githubusercontent.com/Hack-HQ/hackhq/main/.github/scripts/listings.json"
    )

    def parse(self, payload: bytes, *, seen_at: datetime) -> ParseResult:
        result = ParseResult()
        listings = json.loads(payload)
        if not isinstance(listings, list):
            raise ValueError("expected a JSON list of listings")
        for item in listings:
            if not isinstance(item, dict) or not self._wanted(item):
                continue
            label = str(item.get("title") or item.get("id") or "(no title)")
            try:
                result.events.append(self._event(item, seen_at))
            except (ValueError, ValidationError) as error:
                result.skipped.append(f"{label}: {str(error).splitlines()[0]}")
        return result

    @staticmethod
    def _wanted(item: dict[str, Any]) -> bool:
        if not (item.get("active") and item.get("is_visible")):
            return False
        if str(item.get("source", "")).lower() in _EXCLUDED_ORIGINS:
            return False
        host = urlsplit(str(item.get("url", ""))).hostname or ""
        return not any(host == h or host.endswith(f".{h}") for h in _EXCLUDED_HOSTS)

    def _event(self, item: dict[str, Any], seen_at: datetime) -> Event:
        organizer = str(item.get("company_name") or "").strip()
        places = item.get("locations") if isinstance(item.get("locations"), list) else []
        facts = {
            "title": _clean_title(str(item.get("title") or ""), organizer),
            "organizer": organizer or None,
            "url": item.get("url"),
            "type": EventType.HACKATHON,
            "format": _FORMATS.get(str(item.get("format", "")).lower(), EventFormat.UNKNOWN),
            "location": _location(places),
            "dates": {
                "registration_deadline": _day(item.get("deadline"), end_of_day=True),
                "starts_at": _day(item.get("startDate")),
                "ends_at": _day(item.get("endDate"), end_of_day=True),
            },
            "prize": parse_prize(item.get("prize")),
            "eligibility": _eligibility(str(item.get("title") or "")),
        }
        return Event.model_validate(
            {
                **facts,
                "id": f"{self.name}:{item['id']}",
                "sources": [{"name": self.name, "url": item.get("url"), "source_id": item["id"]}],
                "first_seen": seen_at,
                "last_seen": seen_at,
                "content_hash": content_hash(facts),
            }
        )
