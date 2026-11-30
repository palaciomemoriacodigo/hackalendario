"""The dev.events collector, checked against a recorded copy of the real feed (2026-11-28)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from hackalendario.models import Continent, EventFormat, FeeStatus, TriState
from hackalendario.sources.base import ParseResult
from hackalendario.sources.dev_events import DevEventsSource

FIXTURE = Path(__file__).parent / "fixtures" / "dev_events_rss.xml"
SEEN_AT = datetime(2026, 11, 28, 5, 17, tzinfo=UTC)


@pytest.fixture(scope="module")
def parsed() -> ParseResult:
    return DevEventsSource().parse(FIXTURE.read_bytes(), seen_at=SEEN_AT)


def _by_title(parsed: ParseResult, fragment: str):
    return next(event for event in parsed.events if fragment in event.title)


def test_every_item_of_the_recorded_feed_becomes_an_event(parsed: ParseResult) -> None:
    assert len(parsed.events) == 11
    assert parsed.skipped == []
    assert all(event.id.startswith("dev-events:") for event in parsed.events)
    assert all(str(event.url).startswith("https://dev.events/") for event in parsed.events)


def test_in_person_event_with_a_date_range(parsed: ParseResult) -> None:
    event = _by_title(parsed, "Barcelona Hackathon 2026")
    assert event.format is EventFormat.IN_PERSON
    assert event.location.city == "Barcelona"
    assert event.location.country == "ES"
    assert event.location.continent is Continent.EUROPE
    assert event.dates.starts_at == datetime(2026, 12, 11, tzinfo=UTC)
    assert event.dates.ends_at == datetime(2026, 12, 13, 23, 59, 59, tzinfo=UTC)


def test_online_event_has_no_location(parsed: ParseResult) -> None:
    event = _by_title(parsed, "Sycora AI Hackathon")
    assert event.format is EventFormat.ONLINE
    assert event.location.city is None and event.location.country is None
    assert event.dates.starts_at == datetime(2027, 1, 16, tzinfo=UTC)
    assert event.dates.ends_at == datetime(2027, 1, 31, 23, 59, 59, tzinfo=UTC)


def test_range_across_months(parsed: ParseResult) -> None:
    event = _by_title(parsed, "Teens in AI")
    assert event.dates.starts_at == datetime(2027, 1, 18, tzinfo=UTC)
    assert event.dates.ends_at == datetime(2027, 4, 22, 23, 59, 59, tzinfo=UTC)


def test_the_description_date_wins_over_a_wrong_year_on_the_image(parsed: ParseResult) -> None:
    # The feed says January 3, 2027; the preview image prints "Jan 3 - Jan 3 2026".
    event = _by_title(parsed, "SCALEFORGE")
    assert event.dates.starts_at == datetime(2027, 1, 3, tzinfo=UTC)
    assert event.dates.ends_at == datetime(2027, 1, 3, 23, 59, 59, tzinfo=UTC)


def test_country_names_that_need_care(parsed: ParseResult) -> None:
    assert _by_title(parsed, "Fountain Hackathon").location.country == "TR"
    assert _by_title(parsed, "HSK Chain").location.country == "KR"


def test_what_the_feed_does_not_say_stays_unknown(parsed: ParseResult) -> None:
    # "Commit Athens 2: a free evening hackathon" says "free" in its title: still not inferred.
    for event in parsed.events:
        assert event.cost.entry_fee.status is FeeStatus.UNKNOWN
        assert event.eligibility.audiences == []
        assert event.team.solo_allowed is TriState.UNKNOWN
        assert event.languages == []


def test_topic_categories_are_kept_as_source_tags(parsed: ParseResult) -> None:
    event = _by_title(parsed, "Q2 DataRide")
    assert event.source_tags == ["Data Science"]


def _feed(description: str, *, category: str = "hackathon", title: str = "Some Hack") -> bytes:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel><item>
<title><![CDATA[{title}]]></title>
<link>https://dev.events/conferences/some-hack</link>
<guid>some-hack</guid>
<description><![CDATA[{description}]]></description>
<category>{category}</category>
</item></channel></rss>""".encode()


def test_items_that_do_not_fit_are_skipped_not_fatal() -> None:
    parsed = DevEventsSource().parse(_feed("No date here."), seen_at=SEEN_AT)
    assert parsed.events == []
    assert len(parsed.skipped) == 1 and "Some Hack" in parsed.skipped[0]


def test_other_categories_are_ignored() -> None:
    payload = _feed(
        "Some Hack is happening on May 2, 2027, Online. More information: https://dev.events/x",
        category="conference",
    )
    assert DevEventsSource().parse(payload, seen_at=SEEN_AT).events == []


def test_markup_in_a_title_is_rejected() -> None:
    payload = _feed(
        "x is happening on May 2, 2027, Online. More information: https://dev.events/x",
        title="Hack <script>alert(1)</script>",
    )
    parsed = DevEventsSource().parse(payload, seen_at=SEEN_AT)
    assert parsed.events == []
    assert len(parsed.skipped) == 1


def test_missing_date_range_leaves_the_end_unknown() -> None:
    payload = _feed(
        "Some Hack is happening on May 2, 2027 in Murcia, Spain, Europe. "
        "More information: https://dev.events/x"
    )
    (event,) = DevEventsSource().parse(payload, seen_at=SEEN_AT).events
    assert event.dates.ends_at is None
    assert event.location.city == "Murcia" and event.location.country == "ES"


def test_xml_with_an_entity_bomb_is_refused() -> None:
    bomb = b"""<?xml version="1.0"?>
<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">]>
<rss><channel><item><title>&lol2;</title></item></channel></rss>"""
    with pytest.raises(Exception, match=r"(?i)entit"):
        DevEventsSource().parse(bomb, seen_at=SEEN_AT)
