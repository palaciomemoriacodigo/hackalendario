"""Events added by hand: the file, how they enter the catalog and what they replace."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from hackalendario.curated import CURATED, CuratedEvent, CuratedFile, load_curated
from hackalendario.models import Catalog, FeeStatus
from hackalendario.paths import RepoPaths
from hackalendario.run import run_pipeline
from hackalendario.sources import Source
from hackalendario.validate import validate_repo

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
BOILERMAKE = "hackhq:9cce61d7-2a8c-4731-bdcc-f5668c547084"


def _entry(**changes: Any) -> dict[str, Any]:
    return {
        "id": "curated:sample-hack-2027",
        "checked": "2026-11-29",
        "title": "Sample Hack 2027",
        "url": "https://example.org/",
        "type": "hackathon",
        "format": "in_person",
        "location": {"city": "Murcia", "country": "ES", "continent": "EU"},
        "dates": {"starts_at": "2027-03-05T00:00:00Z", "ends_at": "2027-03-07T00:00:00Z"},
        "cost": {"entry_fee": {"status": "free"}},
        **changes,
    }


def test_committed_file_is_valid(repo_root: Path) -> None:
    curated = load_curated(RepoPaths(repo_root).curated)
    assert curated.events, "the committed file should hold the events added by hand"
    for entry in curated.events:
        assert entry.checked <= date.today()
        assert entry.to_event(NOW).sources[0].name == CURATED


def test_missing_file_means_no_events(tmp_path: Path) -> None:
    assert load_curated(tmp_path / "events.yaml").events == []


def test_entry_becomes_an_event_read_on_its_website() -> None:
    event = CuratedEvent.model_validate(_entry()).to_event(NOW)
    assert event.id == "curated:sample-hack-2027"
    assert (event.location.city, event.location.country) == ("Murcia", "ES")
    assert event.cost.entry_fee.status is FeeStatus.FREE
    assert event.verified is not None
    assert event.verified.checked == date(2026, 11, 29)
    assert str(event.sources[0].url) == "https://example.org/"
    # The fingerprint depends on the facts only, not on the day the page was read.
    later = CuratedEvent.model_validate(_entry(checked="2026-12-20")).to_event(NOW)
    assert later.content_hash == event.content_hash


@pytest.mark.parametrize(
    "entry",
    [
        _entry(id="hackhq:not-ours"),  # only its own namespace
        _entry(url="http://example.org/"),  # not https
        _entry(title="<b>Sample</b>"),  # markup
        _entry(replaces=["not an id"]),
        _entry(surprise=1),  # unknown field
        _entry(team={"solo_allowed": True}),  # unquoted YAML yes
    ],
)
def test_bad_entries_are_rejected(entry: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        CuratedEvent.model_validate(entry)


def test_an_event_cannot_be_listed_twice() -> None:
    with pytest.raises(ValidationError):
        CuratedFile.model_validate({"events": [_entry(), _entry()]})


def test_registration_is_unknown_unless_the_entry_states_it() -> None:
    assert CuratedEvent.model_validate(_entry()).to_event(NOW).registration == "unknown"
    waiting = CuratedEvent.model_validate(_entry(registration="waitlist")).to_event(NOW)
    assert waiting.registration == "waitlist"
    with pytest.raises(ValidationError):
        CuratedEvent.model_validate(_entry(registration="full"))


# ---- inside the full run ----------------------------------------------------


def _feed(source: Source) -> bytes:
    name = {"dev-events": "dev_events_rss.xml", "hackhq": "hackhq_listings.json"}[source.name]
    return (FIXTURES / name).read_bytes()


def _write(paths: RepoPaths, *entries: dict[str, Any]) -> None:
    paths.curated.write_text(json.dumps({"events": list(entries)}), encoding="utf-8")


@pytest.fixture
def workdir(config_copy: Path) -> RepoPaths:
    tmp_path = config_copy
    (tmp_path / "data").mkdir()
    paths = RepoPaths(tmp_path)
    paths.verified.write_text("events: []\n", encoding="utf-8")
    _write(paths)
    return paths


def _catalog(paths: RepoPaths) -> Catalog:
    return Catalog.model_validate(json.loads(paths.catalog.read_text(encoding="utf-8")))


def test_run_adds_events_written_by_hand(workdir: RepoPaths) -> None:
    baseline = run_pipeline(workdir, NOW, fetch=_feed).active

    _write(workdir, _entry())
    report = run_pipeline(workdir, NOW, fetch=_feed)

    assert (report.curated, report.curated_finished) == (1, [])
    assert report.active == baseline + 1
    event = next(e for e in _catalog(workdir).events if e.id == "curated:sample-hack-2027")
    assert event.verified is not None
    assert json.loads(workdir.meta.read_text(encoding="utf-8"))["curated"] == 1
    assert validate_repo(workdir) == []

    # The second run does not count it as new again, and keeps the day it was first seen.
    later = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    again = run_pipeline(workdir, later, fetch=_feed)
    assert again.added == 0
    event = next(e for e in _catalog(workdir).events if e.id == "curated:sample-hack-2027")
    assert (event.first_seen, event.last_seen) == (NOW, later)


def test_a_replaced_listing_leaves_the_catalog(workdir: RepoPaths) -> None:
    run_pipeline(workdir, NOW, fetch=_feed)
    assert any(event.id == BOILERMAKE for event in _catalog(workdir).events)

    # The organizer's website gives other dates than the source: the hand-written entry stays.
    _write(workdir, _entry(title="BoilerMake XIV", replaces=[BOILERMAKE]))
    run_pipeline(workdir, NOW, fetch=_feed)

    ids = [event.id for event in _catalog(workdir).events]
    assert BOILERMAKE not in ids
    assert "curated:sample-hack-2027" in ids


def test_an_entry_that_is_over_is_reported_and_left_out(workdir: RepoPaths) -> None:
    over = _entry(dates={"starts_at": "2026-10-01T00:00:00Z", "ends_at": "2026-10-02T00:00:00Z"})
    _write(workdir, over)
    report = run_pipeline(workdir, NOW, fetch=_feed)

    assert report.curated == 0
    assert report.curated_finished == ["curated:sample-hack-2027"]
    assert all(event.id != "curated:sample-hack-2027" for event in _catalog(workdir).events)


def test_a_broken_file_is_reported_by_validate(workdir: RepoPaths) -> None:
    run_pipeline(workdir, NOW, fetch=_feed)
    workdir.curated.write_text("events:\n  - id: nope\n", encoding="utf-8")
    problems = validate_repo(workdir)
    assert len(problems) == 1
    assert problems[0].startswith("config/events.yaml")
