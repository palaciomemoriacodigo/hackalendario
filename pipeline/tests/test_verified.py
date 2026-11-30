"""Facts checked by hand: the file, how it is applied and how the run reports it."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from hackalendario.models import Audience, Catalog, Event, FeeStatus, TriState
from hackalendario.paths import RepoPaths
from hackalendario.run import run_pipeline
from hackalendario.sources import Source
from hackalendario.validate import validate_repo
from hackalendario.verified import VerifiedEvent, VerifiedFile, apply_verified, load_verified

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
BOILERMAKE = "hackhq:9cce61d7-2a8c-4731-bdcc-f5668c547084"


def _entry(**facts: Any) -> dict[str, Any]:
    return {
        "id": "sample:one",
        "title": "Sample",
        "checked": "2026-11-29",
        "url": "https://example.org/faq",
        **facts,
    }


def _event(event_data: dict[str, Any], **changes: Any) -> Event:
    return Event.model_validate({**event_data, "id": "sample:one", **changes})


def test_committed_file_is_valid_and_dated(repo_root: Path) -> None:
    verified = load_verified(RepoPaths(repo_root).verified)
    assert verified.events, "the committed file should hold the hand-checked events"
    for entry in verified.events:
        assert entry.checked <= date.today()


def test_missing_file_means_nothing_checked(tmp_path: Path) -> None:
    assert load_verified(tmp_path / "verified.yaml").events == []


@pytest.mark.parametrize(
    "entry",
    [
        _entry(),  # states nothing
        _entry(cost={"entry_fee": {"status": "free"}}, url="http://example.org"),  # not https
        _entry(team={"solo_allowed": True}),  # unquoted YAML yes
        _entry(cost={"entry_fee": {"status": "free"}}, surprise=1),  # unknown field
        _entry(eligibility={"note": "<b>students</b>"}),  # markup
    ],
)
def test_bad_entries_are_rejected(entry: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        VerifiedEvent.model_validate(entry)


def test_an_event_cannot_be_listed_twice() -> None:
    entry = _entry(beginner_friendly="yes")
    with pytest.raises(ValidationError):
        VerifiedFile.model_validate({"events": [entry, entry]})


def test_checked_facts_are_applied_and_marked(event_data: dict[str, Any]) -> None:
    verified = VerifiedFile.model_validate(
        {
            "events": [
                _entry(
                    cost={"entry_fee": {"status": "free"}},
                    team={"solo_allowed": "yes", "max_size": 4},
                )
            ]
        }
    )
    (event,), unused = apply_verified([_event(event_data)], verified)

    assert unused == []
    assert event.cost.entry_fee.status is FeeStatus.FREE
    assert (event.team.solo_allowed, event.team.max_size) == (TriState.YES, 4)
    assert event.verified is not None
    assert event.verified.checked == date(2026, 11, 29)
    assert str(event.verified.url) == "https://example.org/faq"


def test_fields_the_entry_does_not_mention_keep_the_source_value(
    event_data: dict[str, Any],
) -> None:
    from_source = _event(
        event_data,
        eligibility={"audiences": ["students"], "note": "Student Hackathon"},
        team={"max_size": 5},
    )
    verified = VerifiedFile.model_validate(
        {"events": [_entry(eligibility={"min_age": 18}, team={"solo_allowed": "yes"})]}
    )
    (event,), _ = apply_verified([from_source], verified)

    assert event.eligibility.audiences == [Audience.STUDENTS]
    assert event.eligibility.note == "Student Hackathon"
    assert event.eligibility.min_age == 18
    assert (event.team.solo_allowed, event.team.max_size) == (TriState.YES, 5)


def test_a_checked_fact_replaces_the_source_value(event_data: dict[str, Any]) -> None:
    from_source = _event(event_data, eligibility={"audiences": ["students"]})
    verified = VerifiedFile.model_validate(
        {"events": [_entry(eligibility={"audiences": ["university_students"]})]}
    )
    (event,), _ = apply_verified([from_source], verified)
    assert event.eligibility.audiences == [Audience.UNIVERSITY_STUDENTS]


def test_a_checked_registration_status_is_applied(event_data: dict[str, Any]) -> None:
    verified = VerifiedFile.model_validate({"events": [_entry(registration="closed")]})
    (event,), _ = apply_verified([_event(event_data)], verified)
    assert event.registration == "closed"
    assert event.verified is not None


def test_the_mark_is_rebuilt_on_every_run(event_data: dict[str, Any]) -> None:
    marked = _event(event_data, verified={"checked": "2026-11-01", "url": "https://example.org"})
    (event,), unused = apply_verified([marked], VerifiedFile())
    assert event.verified is None
    assert unused == []


def test_entries_without_an_event_are_reported(event_data: dict[str, Any]) -> None:
    verified = VerifiedFile.model_validate(
        {"events": [_entry(id="sample:gone", beginner_friendly="yes")]}
    )
    (event,), unused = apply_verified([_event(event_data)], verified)
    assert event.verified is None
    assert unused == ["sample:gone"]


# ---- inside the full run ----------------------------------------------------


def _feed(source: Source) -> bytes:
    name = {"dev-events": "dev_events_rss.xml", "hackhq": "hackhq_listings.json"}[source.name]
    return (FIXTURES / name).read_bytes()


@pytest.fixture
def workdir(config_copy: Path) -> RepoPaths:
    tmp_path = config_copy
    (tmp_path / "data").mkdir()
    paths = RepoPaths(tmp_path)
    paths.curated.write_text("events: []\n", encoding="utf-8")
    paths.verified.write_text(
        f"""events:
  - id: {BOILERMAKE}
    title: BoilerMake XIV
    checked: 2026-11-29
    url: https://boilermake.org/
    eligibility:
      audiences: [university_students]
      min_age: 18
  - id: hackhq:00000000-0000-0000-0000-000000000000
    title: An event that is over
    checked: 2026-10-01
    url: https://example.org/
    beginner_friendly: "yes"
""",
        encoding="utf-8",
    )
    return paths


def test_run_applies_checked_facts_and_reports_them(workdir: RepoPaths) -> None:
    report = run_pipeline(workdir, NOW, fetch=_feed)

    assert report.verified == 1
    assert report.verified_unused == ["hackhq:00000000-0000-0000-0000-000000000000"]
    meta = json.loads(workdir.meta.read_text(encoding="utf-8"))
    assert (meta["verified"], len(meta["verified_unused"])) == (1, 1)

    catalog = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    boilermake = next(event for event in catalog.events if event.id == BOILERMAKE)
    # HackHQ says "Student Hackathon"; the event's own page is more precise and wins.
    assert boilermake.eligibility.audiences == [Audience.UNIVERSITY_STUDENTS]
    assert boilermake.eligibility.min_age == 18
    assert boilermake.verified is not None
    assert sum(event.verified is not None for event in catalog.events) == 1
    assert validate_repo(workdir) == []

    # A second run with the entry removed takes the mark and the facts away again.
    workdir.verified.write_text("events: []\n", encoding="utf-8")
    run_pipeline(workdir, NOW, fetch=_feed)
    catalog = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    boilermake = next(event for event in catalog.events if event.id == BOILERMAKE)
    assert boilermake.verified is None
    assert boilermake.eligibility.audiences == [Audience.STUDENTS]


def test_a_broken_file_is_reported_by_validate(workdir: RepoPaths) -> None:
    run_pipeline(workdir, NOW, fetch=_feed)
    workdir.verified.write_text("events:\n  - id: nope\n", encoding="utf-8")
    problems = validate_repo(workdir)
    assert len(problems) == 1
    assert problems[0].startswith("config/verified.yaml")
