"""The daily run: collect, enrich, merge, validate and write the published files."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from hackalendario.config import load_sources
from hackalendario.curated import CURATED, load_curated
from hackalendario.enrich import enrich
from hackalendario.merge import is_finished, merge
from hackalendario.models import SCHEMA_VERSION, Catalog, Event
from hackalendario.paths import RepoPaths
from hackalendario.sources import REGISTRY, Source
from hackalendario.taxonomy import load_taxonomy
from hackalendario.verified import apply_verified, load_verified

Fetcher = Callable[[Source], bytes]


@dataclass
class RunReport:
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)
    active: int = 0
    added: int = 0
    archived: int = 0
    verified: int = 0
    #: Events added by hand that are in the catalog, and entries whose event is over.
    curated: int = 0
    curated_finished: list[str] = field(default_factory=list)
    #: Published events left out because their source has been switched off.
    withdrawn: int = 0
    #: Entries of ``config/verified.yaml`` whose event is no longer in the catalog.
    verified_unused: list[str] = field(default_factory=list)

    @property
    def failed(self) -> list[str]:
        return [name for name, info in self.sources.items() if info["status"] == "failed"]

    @property
    def ok(self) -> bool:
        """False when every enabled source failed: nothing trustworthy was collected."""
        return not self.sources or len(self.failed) < len(self.sources)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _dump(events: list[Event]) -> list[dict[str, Any]]:
    return [event.model_dump(mode="json", exclude_none=True) for event in events]


def _load_events(path: Path) -> list[Event]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Event.model_validate(item) for item in raw.get("events", [])]


def _from_live_sources(events: list[Event], live: set[str]) -> list[Event]:
    """Leave out what came only from a source that is switched off.

    Switching a source off withdraws it: its listings stop being published at the next run
    instead of staying until each event is over.
    """
    return [event for event in events if any(ref.name in live for ref in event.sources)]


def run_pipeline(paths: RepoPaths, now: datetime, fetch: Fetcher | None = None) -> RunReport:
    """Run every enabled source and rewrite ``data/``. ``fetch`` is replaced in tests."""
    fetch = fetch or (lambda source: source.fetch())
    config = load_sources(paths.sources)
    themes, tech = load_taxonomy(paths.themes), load_taxonomy(paths.tech)
    report = RunReport()

    collected: list[Event] = []
    for name in config.enabled:
        source_class = REGISTRY.get(name)
        if source_class is None:
            report.sources[name] = {"status": "failed", "error": "no collector for this source"}
            continue
        try:
            parsed = source_class().parse(fetch(source_class()), seen_at=now)
        except Exception as error:  # one failing source must never stop the others
            report.sources[name] = {"status": "failed", "error": f"{type(error).__name__}: {error}"}
            continue
        collected.extend(enrich(event, themes, tech) for event in parsed.events)
        report.sources[name] = {
            "status": "ok",
            "collected": len(parsed.events),
            "skipped": parsed.skipped,
        }

    # Events added by hand. They win over a source that lists the same event, and may name
    # listings they replace because the organizer's own website contradicts them.
    curated = load_curated(paths.curated)
    collected = [event for event in collected if event.id not in curated.replaced]
    live = {CURATED, *config.enabled}
    published = _from_live_sources(_load_events(paths.catalog), live)
    report.withdrawn = len(_load_events(paths.catalog)) - len(published)
    published = [event for event in published if event.id not in curated.replaced]
    by_hand = [enrich(entry.to_event(now), themes, tech) for entry in curated.events]
    report.curated_finished = sorted(event.id for event in by_hand if is_finished(event, now))
    collected.extend(event for event in by_hand if not is_finished(event, now))

    merged = merge(published, collected, now, priority=[CURATED, *REGISTRY])
    active, report.verified_unused = apply_verified(merged.active, load_verified(paths.verified))
    # An event added by hand was read on its own website by definition.
    read_on = {entry.id: entry.verification() for entry in curated.events}
    active = [
        event.model_copy(update={"verified": read_on[event.id]})
        if event.id in read_on and event.verified is None
        else event
        for event in active
    ]
    report.curated = sum(event.id in read_on for event in active)
    report.verified = sum(event.verified is not None for event in active)
    catalog = Catalog(generated_at=now, count=len(active), events=active)
    _write_json(paths.catalog, catalog.model_dump(mode="json", exclude_none=True))

    archive = paths.archive(now.year)
    kept = _from_live_sources(_load_events(archive), live)
    if merged.finished or len(kept) != len(_load_events(archive)):
        archived = {event.id: event for event in kept}
        archived.update({event.id: event for event in merged.finished})
        _write_json(
            archive,
            {"schema_version": SCHEMA_VERSION, "events": _dump(list(archived.values()))},
        )

    report.active, report.added, report.archived = (
        len(active),
        merged.added,
        len(merged.finished),
    )
    _write_json(
        paths.meta,
        {
            "last_run": now.isoformat().replace("+00:00", "Z"),
            "active": report.active,
            "added": report.added,
            "archived": report.archived,
            "withdrawn": report.withdrawn,
            "curated": report.curated,
            "curated_finished": report.curated_finished,
            "verified": report.verified,
            "verified_unused": report.verified_unused,
            "sources": report.sources,
        },
    )
    return report
