"""dev.events: the public RSS feed of recently added developer events.

Only the feed is read, filtered to the ``hackathon`` category. The feed gives the title, the
start date, the place (or "Online"), topic categories and a link to the event's page on
dev.events. It says nothing about cost, eligibility or team size, so those stay unknown.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar
from urllib.parse import unquote
from xml.etree.ElementTree import Element

from defusedxml import ElementTree
from pydantic import ValidationError

from hackalendario.geo import continent_code, country_code
from hackalendario.models import Event, EventFormat, EventType
from hackalendario.sources.base import ParseResult, Source, content_hash

_MONTHS = {
    name: number
    for number, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for name in names
}

# "<title> is happening on January 16, 2027, Online. More information: <link>"
# "<title> is happening on December 5, 2026 in Seoul, South Korea, Asia. More information: ..."
_DESCRIPTION = re.compile(
    r" is happening on (?P<month>[A-Za-z]+) (?P<day>\d{1,2}), (?P<year>\d{4})"
    r"(?: in (?P<place>.+?))?(?P<online>, Online)?\. More information: ",
)
# Date text drawn on the preview image, for example "Jan 16-31 2027" or "Jan 18 - Apr 22 2027".
_IMAGE_DATE = re.compile(r"l_text:Lato_40:([^,/]+)")
_RANGE = re.compile(
    r"^[A-Za-z]{3,9} \d{1,2}"
    r"(?:-(?P<day>\d{1,2})| - (?P<month2>[A-Za-z]{3,9}) (?P<day2>\d{1,2}))? \d{4}$"
)
_MAX_DURATION = timedelta(days=366)


def _text(item: Element, tag: str) -> str:
    return (item.findtext(tag) or "").strip()


def _end_date(start: datetime, enclosure_url: str) -> datetime | None:
    """Last day of the event, read from the date range printed on the preview image."""
    found = _IMAGE_DATE.search(enclosure_url)
    if not found:
        return None
    match = _RANGE.match(unquote(unquote(found.group(1))).strip())
    if not match:
        return None
    if match["day"]:
        month, day = start.month, int(match["day"])
    elif match["month2"]:
        month = _MONTHS.get(match["month2"].lower())
        day = int(match["day2"])
        if month is None:
            return None
    else:
        month, day = start.month, start.day
    year = start.year if (month, day) >= (start.month, start.day) else start.year + 1
    try:
        end = datetime(year, month, day, 23, 59, 59, tzinfo=UTC)
    except ValueError:
        return None
    return end if timedelta(0) <= end - start <= _MAX_DURATION else None


class DevEventsSource(Source):
    name: ClassVar[str] = "dev-events"
    url: ClassVar[str] = "https://dev.events/rss.xml?category=hackathon"

    def parse(self, payload: bytes, *, seen_at: datetime) -> ParseResult:
        result = ParseResult()
        root = ElementTree.fromstring(payload)
        for item in root.iterfind("./channel/item"):
            title = _text(item, "title")
            try:
                result.events.append(self._event(item, title, seen_at))
            except (ValueError, ValidationError) as error:
                reason = str(error).splitlines()[0]
                result.skipped.append(f"{title or '(no title)'}: {reason}")
        return result

    def _event(self, item: Element, title: str, seen_at: datetime) -> Event:
        guid = _text(item, "guid")
        link = _text(item, "link")
        categories = [(node.text or "").strip() for node in item.iterfind("category")]
        if "hackathon" not in {category.lower() for category in categories}:
            raise ValueError("not in the hackathon category")

        described = _DESCRIPTION.search(_text(item, "description"))
        if not described:
            raise ValueError("description does not match the expected pattern")
        month = _MONTHS.get(described["month"].lower())
        if month is None:
            raise ValueError(f"unknown month {described['month']!r}")
        start = datetime(int(described["year"]), month, int(described["day"]), tzinfo=UTC)

        enclosure = item.find("enclosure")
        end = _end_date(start, enclosure.get("url", "") if enclosure is not None else "")

        location: dict[str, Any] = {}
        if described["place"]:
            parts = [part.strip() for part in described["place"].split(",")]
            continent = continent_code(parts[-1])
            if continent:
                parts = parts[:-1]
                location["continent"] = continent
            if parts:
                code = country_code(parts[-1])
                if code:
                    location["country"] = code
                    parts = parts[:-1]
            if parts:
                location["city"] = ", ".join(parts)

        if described["online"] and described["place"]:
            event_format = EventFormat.HYBRID
        elif described["online"]:
            event_format = EventFormat.ONLINE
        elif described["place"]:
            event_format = EventFormat.IN_PERSON
        else:
            event_format = EventFormat.UNKNOWN

        tags = [category for category in categories if category.lower() != "hackathon"]
        facts = {
            "title": title,
            "url": link,
            "type": EventType.HACKATHON,
            "format": event_format,
            "location": location,
            "dates": {"starts_at": start, "ends_at": end},
            "source_tags": tags,
        }
        return Event.model_validate(
            {
                **facts,
                "id": f"{self.name}:{guid}",
                "sources": [{"name": self.name, "url": link, "source_id": guid}],
                "first_seen": seen_at,
                "last_seen": seen_at,
                "content_hash": content_hash(facts),
            }
        )
