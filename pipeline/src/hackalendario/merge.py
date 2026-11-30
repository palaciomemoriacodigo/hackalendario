"""Merge what was collected today with what was already published.

Feeds list recently added events, so an event disappearing from a feed is normal: it stays in
the catalog until it is over. A source that fails keeps its previously published events.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from hackalendario.models import Event

#: An event leaves the active catalog this long after its last known date.
GRACE = timedelta(days=1)
#: An event without any date leaves after this long without being seen.
UNDATED_TTL = timedelta(days=60)


@dataclass
class MergeResult:
    active: list[Event]
    finished: list[Event]
    added: int


def _last_date(event: Event) -> datetime | None:
    dates = event.dates
    known = [d for d in (dates.ends_at, dates.submission_deadline, dates.starts_at) if d]
    return max(known) if known else None


def is_finished(event: Event, now: datetime) -> bool:
    last = _last_date(event)
    if last is None:
        return now - event.last_seen > UNDATED_TTL
    return now - last > GRACE


def _sort_key(event: Event) -> tuple[bool, datetime, str]:
    start = event.dates.starts_at or event.dates.submission_deadline or event.dates.ends_at
    return (start is None, start or event.first_seen, event.title.casefold())


def _same_event_key(event: Event) -> tuple[str, date] | None:
    """Two listings are the same event when name and start day match. Undated ones never merge."""
    if event.dates.starts_at is None:
        return None
    return (re.sub(r"[\W_]+", "", event.title.casefold()), event.dates.starts_at.date())


def drop_duplicates(events: list[Event], priority: list[str]) -> list[Event]:
    """Keep one listing per event: the one from the source that comes first in ``priority``.

    The kept listing remembers every source that listed the event.
    """

    def rank(event: Event) -> int:
        name = event.sources[0].name
        return priority.index(name) if name in priority else len(priority)

    kept: dict[tuple[str, date], Event] = {}
    unique: list[Event] = []
    for event in sorted(events, key=rank):
        key = _same_event_key(event)
        if key is None:
            unique.append(event)
        elif key not in kept:
            kept[key] = event
            unique.append(event)
        else:
            winner = kept[key]
            known = {source.name for source in winner.sources}
            extra = [source for source in event.sources if source.name not in known]
            if extra:
                merged = winner.model_copy(update={"sources": [*winner.sources, *extra]})
                unique[unique.index(winner)] = merged
                kept[key] = merged
    return unique


def merge(
    published: list[Event],
    collected: list[Event],
    now: datetime,
    priority: list[str] | None = None,
) -> MergeResult:
    collected = drop_duplicates(collected, priority or [])
    winners = {event.id for event in collected}
    keys = {key for event in collected if (key := _same_event_key(event))}
    # A published listing that lost to another source today is replaced by the winner.
    published = [
        event for event in published if event.id in winners or _same_event_key(event) not in keys
    ]
    by_id = {event.id: event for event in published}
    added = 0
    for event in collected:
        previous = by_id.get(event.id)
        if previous is None:
            added += 1
            by_id[event.id] = event
        else:
            by_id[event.id] = event.model_copy(update={"first_seen": previous.first_seen})

    active, finished = [], []
    for event in by_id.values():
        (finished if is_finished(event, now) else active).append(event)
    return MergeResult(
        active=sorted(active, key=_sort_key),
        finished=sorted(finished, key=_sort_key),
        added=added,
    )
