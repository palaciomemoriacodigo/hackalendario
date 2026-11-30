"""The HackHQ collector, checked against a sample of the real data file (2026-11-28)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from hackalendario.models import Audience, EventFormat, FeeStatus
from hackalendario.sources.base import ParseResult
from hackalendario.sources.hackhq import HackHQSource

FIXTURE = Path(__file__).parent / "fixtures" / "hackhq_listings.json"
SEEN_AT = datetime(2026, 11, 28, 5, 17, tzinfo=UTC)


@pytest.fixture(scope="module")
def parsed() -> ParseResult:
    return HackHQSource().parse(FIXTURE.read_bytes(), seen_at=SEEN_AT)


def _by_title(parsed: ParseResult, fragment: str):
    return next(event for event in parsed.events if fragment in event.title)


def test_only_active_listings_from_allowed_origins_are_kept(parsed: ParseResult) -> None:
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(raw) == 16
    assert len(parsed.events) == 11
    assert parsed.skipped == []
    titles = " | ".join(event.title for event in parsed.events)
    assert "DeveloperWeek" not in titles  # HackHQ took it from Devpost
    assert "CUhackit" not in titles  # HackHQ took it from MLH
    assert "Arcangel" not in titles  # links to Luma
    assert "804 Hacks" not in titles  # no longer active


def test_titles_lose_the_dates_and_status_notes(parsed: ParseResult) -> None:
    titles = {event.title for event in parsed.events}
    assert "TreeHacks 2027" in titles
    assert "BoilerMake XIV" in titles
    assert "Hackville" in titles
    assert "Hack@Brown 2027" in titles


def test_us_state_is_not_mistaken_for_canada(parsed: ParseResult) -> None:
    event = _by_title(parsed, "DiamondHacks")
    assert (event.location.city, event.location.region, event.location.country) == (
        "La Jolla",
        "CA",
        "US",
    )
    assert _by_title(parsed, "Hackville").location.country == "CA"  # Mississauga, ON


def test_dates_format_and_official_link(parsed: ParseResult) -> None:
    event = _by_title(parsed, "TreeHacks")
    assert event.format is EventFormat.IN_PERSON
    assert event.organizer == "Stanford"
    assert event.dates.starts_at == datetime(2027, 2, 12, tzinfo=UTC)
    assert event.dates.ends_at == datetime(2027, 2, 14, 23, 59, 59, tzinfo=UTC)
    assert str(event.url) == "https://treehacks.com/"


def test_online_and_multi_city_events_have_no_single_place(parsed: ParseResult) -> None:
    assert _by_title(parsed, "Game Off").format is EventFormat.ONLINE
    assert _by_title(parsed, "Game Off").location.city is None
    assert _by_title(parsed, "CASSINI").location.city is None


def test_prize_text_and_amount(parsed: ParseResult) -> None:
    cassini = _by_title(parsed, "CASSINI").prize
    assert (cassini.amount_original, cassini.currency, cassini.amount_usd) == (9000, "EUR", None)
    assert cassini.note == "€9,000 in prizes"
    la_hacks = _by_title(parsed, "LA Hacks").prize
    assert (la_hacks.amount_usd, la_hacks.currency) == (60000, "USD")
    assert _by_title(parsed, "TreeHacks").prize.note is None  # "TBA" is not a prize


def test_undated_listing_is_kept_without_dates(parsed: ParseResult) -> None:
    event = _by_title(parsed, "ElleHacks")
    assert event.dates.starts_at is None and event.dates.ends_at is None


def test_audience_is_kept_when_hackhq_states_it(parsed: ParseResult) -> None:
    by_audience: dict[str, list[str]] = {}
    for event in parsed.events:
        for audience in event.eligibility.audiences:
            by_audience.setdefault(audience, []).append(event.title)
    assert sorted(by_audience[Audience.STUDENTS]) == [
        "BoilerMake XIV",
        "ElleHacks 2027",
        "Hack@Brown 2027",
        "HackIllinois 2027",
        "LA Hacks",
    ]
    assert by_audience[Audience.UNIVERSITY_STUDENTS] == ["Hackville"]
    assert _by_title(parsed, "Hackville").eligibility.note == "College Hackathon"
    # No note about the audience, however obvious the name looks: not confirmed.
    assert _by_title(parsed, "TreeHacks").eligibility.audiences == []
    assert _by_title(parsed, "Game Off").eligibility.audiences == []


def test_cost_is_never_read_from_free_text(parsed: ParseResult) -> None:
    for event in parsed.events:
        assert event.cost.entry_fee.status is FeeStatus.UNKNOWN


@pytest.mark.parametrize(
    ("title", "audiences", "note"),
    [
        (
            "Sierra Hacks 2026 — Oct 24, 2026 (High School Hackathon; Registration Open)",
            [Audience.HIGH_SCHOOL_STUDENTS],
            "High School Hackathon",
        ),
        (
            "804 Hacks 2026 — Oct 18, 2026 (Student Hackathon, Ages 13–18; Registration Open)",
            [Audience.STUDENTS],
            "Student Hackathon, Ages 13–18",
        ),
        ("SBUHacks 2026 (Collegiate Hackathon; Open)", [Audience.UNIVERSITY_STUDENTS], None),
        # The audience is read from HackHQ's note only, never from the name or the status.
        ("Student Builders Hack — Mar 1, 2027", [], None),
        ("Example Hack — Mar 1, 2027 (Registration Open; Students Welcome)", [], None),
        ("Example Hack (Multi-City; Registration Opening Soon)", [], None),
    ],
)
def test_audience_comes_only_from_the_first_part_of_the_note(
    title: str, audiences: list[Audience], note: str | None
) -> None:
    (event,) = HackHQSource().parse(_listing(title=title), seen_at=SEEN_AT).events
    assert event.eligibility.audiences == audiences
    if note:
        assert event.eligibility.note == note
    if not audiences:
        assert event.eligibility.note is None


def _listing(**changes: Any) -> bytes:
    base = {
        "id": "abc-123",
        "company_name": "Example Org",
        "title": "Example Hack — Mar 1, 2027",
        "url": "https://example.org/hack",
        "locations": ["Murcia, Spain"],
        "format": "In-Person",
        "prize": "TBA",
        "active": True,
        "is_visible": True,
        "source": "organizer-site",
        "startDate": "2027-03-01",
        "endDate": "2027-03-02",
        "deadline": "2027-02-20",
    }
    return json.dumps([{**base, **changes}]).encode()


def test_registration_deadline_and_country_by_name() -> None:
    (event,) = HackHQSource().parse(_listing(), seen_at=SEEN_AT).events
    assert event.dates.registration_deadline == datetime(2027, 2, 20, 23, 59, 59, tzinfo=UTC)
    assert (event.location.city, event.location.country) == ("Murcia", "ES")


@pytest.mark.parametrize(
    "changes",
    [
        {"url": "http://example.org/hack"},
        {"title": "Hack <img src=x onerror=alert(1)>"},
        {"endDate": "2027-02-01"},
    ],
)
def test_listings_that_break_the_model_are_skipped(changes: dict[str, Any]) -> None:
    parsed = HackHQSource().parse(_listing(**changes), seen_at=SEEN_AT)
    assert parsed.events == [] and len(parsed.skipped) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"source": "devpost"},
        {"source": "MLH"},
        {"url": "https://some-event.devpost.com/"},
        {"url": "https://lu.ma/abc"},
        {"active": False},
        {"is_visible": False},
    ],
)
def test_excluded_listings_are_ignored_silently(changes: dict[str, Any]) -> None:
    parsed = HackHQSource().parse(_listing(**changes), seen_at=SEEN_AT)
    assert parsed.events == [] and parsed.skipped == []


def test_unexpected_payload_is_an_error() -> None:
    with pytest.raises(ValueError, match="list"):
        HackHQSource().parse(b'{"not": "a list"}', seen_at=SEEN_AT)
