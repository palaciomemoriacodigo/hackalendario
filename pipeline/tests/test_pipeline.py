"""Enrichment, merge, source configuration and the full run, all offline."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from hackalendario.config import SourceConfig, load_sources
from hackalendario.enrich import classify
from hackalendario.geo import continent_code, country_code
from hackalendario.http import FetchError, polite_get
from hackalendario.merge import merge
from hackalendario.models import Catalog, Continent, Event
from hackalendario.paths import RepoPaths
from hackalendario.run import run_pipeline
from hackalendario.sources import Source
from hackalendario.taxonomy import load_taxonomy
from hackalendario.validate import validate_repo

FIXTURES = Path(__file__).parent / "fixtures"
PAYLOADS = {
    "dev-events": (FIXTURES / "dev_events_rss.xml").read_bytes(),
    "hackhq": (FIXTURES / "hackhq_listings.json").read_bytes(),
}
NOW = datetime(2026, 11, 28, 5, 17, tzinfo=UTC)


# ---- geo -------------------------------------------------------------------


@pytest.mark.parametrize(
    "name,code",
    [("Spain", "ES"), ("Türkiye", "TR"), ("Turkey", "TR"), ("UK", "GB"), ("South Korea", "KR")],
)
def test_country_code(name: str, code: str) -> None:
    assert country_code(name) == code


def test_unrecognized_places_stay_unknown() -> None:
    assert country_code("Nowhereland") is None
    assert country_code(None) is None
    assert continent_code("Atlantis") is None
    assert continent_code("Europe") is Continent.EUROPE


# ---- enrichment ------------------------------------------------------------


@pytest.fixture(scope="module")
def themes(repo_root: Path):
    return load_taxonomy(repo_root / "config" / "themes.yaml")


@pytest.fixture(scope="module")
def tech(repo_root: Path):
    return load_taxonomy(repo_root / "config" / "tech.yaml")


def test_themes_from_tags(themes) -> None:
    assert classify("Q2 DataRide 2027", ["Data Science"], themes) == ["data"]
    assert classify("Sycora Hackathon", ["Artificial Intelligence (AI)"], themes) == ["ai-ml"]


def test_themes_from_whole_words_in_the_title(themes) -> None:
    assert "ai-ml" in classify("SCALEFORGE NATIONAL AI HACKATHON", [], themes)
    assert "climate" in classify("Climate Hack Madrid", [], themes)


def test_short_synonyms_need_exact_case_and_word_boundaries(themes) -> None:
    assert "ai-ml" not in classify("Maintain the chain", [], themes)
    assert "ai-ml" not in classify("Hackathon in Dubai", [], themes)
    assert "ai-ml" not in classify("ai lowercase", [], themes)


def test_generic_tags_add_no_theme(themes) -> None:
    assert classify("START Hack League Zurich", ["Startup", "Tech"], themes) == []


def test_tech_from_title(tech) -> None:
    assert classify("PyData Python and SQL sprint", [], tech) == ["python", "sql"]


# ---- source configuration ---------------------------------------------------


@pytest.mark.parametrize("status", ["unclear", "forbidden", "pending"])
def test_only_reviewed_clear_sources_can_be_enabled(status: str) -> None:
    with pytest.raises(ValidationError, match="'clear'"):
        SourceConfig(enabled=True, status=status, terms_reviewed="2026-11-28")


def test_enabling_needs_a_review_date() -> None:
    with pytest.raises(ValidationError, match="terms_reviewed"):
        SourceConfig(enabled=True, status="clear")


def test_committed_configuration(repo_root: Path) -> None:
    config = load_sources(repo_root / "config" / "sources.yaml")
    assert config.enabled == ["dev-events", "hackhq"]
    # Its terms rule out collecting its listings: see docs/SOURCES.md.
    assert config.sources["kaggle"].status == "forbidden"
    assert config.sources["devpost"].status == "forbidden"
    assert not config.sources["devpost"].enabled


# ---- http ------------------------------------------------------------------


def test_non_https_urls_are_refused_before_any_request() -> None:
    with pytest.raises(FetchError, match="non-https"):
        polite_get("http://example.org/feed.xml")


# ---- merge -----------------------------------------------------------------


def _event(event_data: dict[str, Any], **changes: Any) -> Event:
    return Event.model_validate({**event_data, **changes})


def test_merge_keeps_first_seen_and_counts_new(event_data: dict[str, Any]) -> None:
    old = _event(event_data, first_seen="2026-11-01T00:00:00Z", last_seen="2026-11-20T00:00:00Z")
    again = _event(event_data, first_seen=NOW.isoformat(), last_seen=NOW.isoformat())
    fresh = _event(
        event_data, id="fixture:brand-new", title="Another Hack", first_seen=NOW, last_seen=NOW
    )

    result = merge([old], [again, fresh], NOW)

    assert result.added == 1
    kept = next(event for event in result.active if event.id == old.id)
    assert kept.first_seen == old.first_seen
    assert kept.last_seen == NOW


def test_event_missing_from_the_feed_stays_until_it_is_over(event_data: dict[str, Any]) -> None:
    upcoming = _event(event_data)  # ends 2027-01-17
    assert [event.id for event in merge([upcoming], [], NOW).active] == [upcoming.id]

    after = datetime(2027, 1, 19, 20, 0, tzinfo=UTC)
    result = merge([upcoming], [], after)
    assert result.active == [] and [event.id for event in result.finished] == [upcoming.id]


def test_undated_event_expires_after_not_being_seen(event_data: dict[str, Any]) -> None:
    undated = _event(event_data, dates={})
    assert merge([undated], [], undated.last_seen + timedelta(days=59)).finished == []
    assert merge([undated], [], undated.last_seen + timedelta(days=61)).active == []


def test_active_events_are_sorted_by_start_date(catalog_data: dict[str, Any]) -> None:
    events = [Event.model_validate(item) for item in catalog_data["events"]]
    titles = [event.title for event in merge(events, [], NOW).active]
    assert titles[0].startswith("Open Data Weekend")  # the only one with a date comes first


# ---- full run --------------------------------------------------------------


@pytest.fixture
def workdir(config_copy: Path) -> RepoPaths:
    tmp_path = config_copy
    # The committed hand-checked facts change over time; these runs start without any.
    (tmp_path / "config" / "verified.yaml").write_text("events: []\n", encoding="utf-8")
    (tmp_path / "config" / "events.yaml").write_text("events: []\n", encoding="utf-8")
    (tmp_path / "data").mkdir()
    return RepoPaths(tmp_path)


def _feed(source: Source) -> bytes:
    return PAYLOADS[source.name]


def _empty(source: Source) -> bytes:
    return b"<rss><channel/></rss>" if source.name == "dev-events" else b"[]"


def test_run_writes_a_valid_enriched_catalog(workdir: RepoPaths) -> None:
    report = run_pipeline(workdir, NOW, fetch=_feed)

    assert report.ok and report.failed == []
    assert report.sources["dev-events"]["collected"] == 11
    assert report.sources["hackhq"]["collected"] == 11
    # Fountain Hackathon ended on 2026-11-29: still inside the one-day grace period.
    assert (report.active, report.added, report.archived) == (22, 22, 0)

    catalog = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    assert catalog.count == 22
    assert validate_repo(workdir) == []
    barcelona = next(event for event in catalog.events if "Barcelona" in event.title)
    assert barcelona.location.country == "ES"
    dataride = next(event for event in catalog.events if "DataRide" in event.title)
    assert dataride.themes == ["data"]

    meta = json.loads(workdir.meta.read_text(encoding="utf-8"))
    assert meta["last_run"] == "2026-11-28T05:17:00Z"
    assert meta["sources"]["dev-events"]["status"] == "ok"


def test_second_run_is_stable_and_archives_what_ended(workdir: RepoPaths) -> None:
    run_pipeline(workdir, NOW, fetch=_feed)
    later = datetime(2026, 12, 20, 5, 17, tzinfo=UTC)

    report = run_pipeline(workdir, later, fetch=_empty)

    assert report.added == 0
    # By 20 December, ten of the twenty-two events ended more than a day ago
    # (seven from dev.events, three from HackHQ). The two undated ones stay.
    assert (report.active, report.archived) == (12, 10)
    archive = json.loads(workdir.archive(2026).read_text(encoding="utf-8"))
    assert len(archive["events"]) == 10
    catalog = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    assert all(event.first_seen == NOW for event in catalog.events)


def test_failing_source_keeps_published_events_and_reports(workdir: RepoPaths) -> None:
    run_pipeline(workdir, NOW, fetch=_feed)

    def broken(_source: Source) -> bytes:
        raise FetchError("site is down")

    report = run_pipeline(workdir, NOW + timedelta(hours=1), fetch=broken)

    assert not report.ok and report.failed == ["dev-events", "hackhq"]
    assert "site is down" in report.sources["dev-events"]["error"]
    catalog = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    assert catalog.count == 22


def test_switching_a_source_off_withdraws_its_events(workdir: RepoPaths) -> None:
    run_pipeline(workdir, NOW, fetch=_feed)
    # Let some HackHQ listings end, so the archive holds something from that source too.
    later = datetime(2026, 12, 20, 5, 17, tzinfo=UTC)
    run_pipeline(workdir, later, fetch=_empty)
    in_archive = json.loads(workdir.archive(2026).read_text(encoding="utf-8"))["events"]
    assert any(event["id"].startswith("hackhq:") for event in in_archive)
    before = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    listed = sum(event.id.startswith("hackhq:") for event in before.events)
    assert listed > 0

    text = workdir.sources.read_text(encoding="utf-8")
    switched_on = "  hackhq:\n    enabled: true\n    status: clear"
    assert switched_on in text
    workdir.sources.write_text(
        text.replace(switched_on, "  hackhq:\n    enabled: false\n    status: forbidden"),
        encoding="utf-8",
    )
    report = run_pipeline(workdir, later + timedelta(days=1), fetch=_empty)

    assert "hackhq" not in report.sources
    assert report.withdrawn == listed
    catalog = Catalog.model_validate(json.loads(workdir.catalog.read_text(encoding="utf-8")))
    assert catalog.count == before.count - listed
    assert not any(event.id.startswith("hackhq:") for event in catalog.events)
    in_archive = json.loads(workdir.archive(2026).read_text(encoding="utf-8"))["events"]
    assert in_archive and not any(event["id"].startswith("hackhq:") for event in in_archive)
    assert validate_repo(workdir) == []


def test_one_failing_source_does_not_stop_the_other(workdir: RepoPaths) -> None:
    def half_broken(source: Source) -> bytes:
        if source.name == "hackhq":
            raise FetchError("site is down")
        return PAYLOADS[source.name]

    report = run_pipeline(workdir, NOW, fetch=half_broken)

    assert report.ok and report.failed == ["hackhq"]
    assert report.active == 11


def test_same_event_from_two_sources_is_listed_once(event_data: dict[str, Any]) -> None:
    def listing(source: str, title: str, **changes: Any) -> Event:
        url = f"https://example.org/{source}"
        return _event(
            event_data,
            id=f"{source}:same",
            title=title,
            url=url,
            sources=[{"name": source, "url": url}],
            **changes,
        )

    from_feed = listing("dev-events", "START Hack: League Zurich")
    official = listing("hackhq", "Start Hack League  Zurich")

    result = merge([], [from_feed, official], NOW, priority=["hackhq", "dev-events"])

    (event,) = result.active
    assert event.id == "hackhq:same"
    assert [source.name for source in event.sources] == ["hackhq", "dev-events"]
    assert result.added == 1

    # Next day the losing listing must not come back from the published catalog.
    again = merge([event, from_feed], [from_feed, official], NOW, priority=["hackhq", "dev-events"])
    assert [item.id for item in again.active] == ["hackhq:same"]


def test_different_days_are_different_events(event_data: dict[str, Any]) -> None:
    first = _event(event_data, id="fixture:a")
    other_day = _event(
        event_data,
        id="fixture:b",
        dates={"starts_at": "2027-02-16T09:00:00+01:00", "ends_at": "2027-02-17T20:00:00+01:00"},
    )
    assert len(merge([], [first, other_day], NOW).active) == 2


def test_enabled_source_without_collector_is_a_validation_problem(workdir: RepoPaths) -> None:
    text = workdir.sources.read_text(encoding="utf-8")
    text = text.replace("  datos-gob-es:\n    enabled: false", "  datos-gob-es:\n    enabled: true")
    workdir.sources.write_text(text, encoding="utf-8")
    (workdir.root / "data" / "hackathons.json").write_text(
        '{"schema_version": 1, "generated_at": "2026-11-28T00:00:00Z", "count": 0, "events": []}',
        encoding="utf-8",
    )
    problems = validate_repo(workdir)
    assert any("datos-gob-es is enabled but has no collector" in problem for problem in problems)
