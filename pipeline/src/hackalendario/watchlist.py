"""Recurring events to look at again: ``config/watchlist.yaml``.

Many events worth listing come back every year but are announced only weeks ahead: student
hackathons in Spain, open-data contests of public administrations, blind challenges in
computational chemistry. This file remembers where their organizers announce them, so a
maintainer can look again from time to time and add the new edition to ``config/events.yaml``
once it has dates.

Nothing in it is published. An entry is a lead, not a fact: ``usually`` records when past
editions ran and is only a hint of when to look.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Self

import yaml
from pydantic import Field, model_validator

from hackalendario.models import CountryCode, HttpsUrl, ShortText, StrictModel

#: An entry is due for another look when it was last read longer ago than this.
REVIEW_EVERY = timedelta(days=30)


class WatchedEvent(StrictModel):
    name: ShortText
    url: HttpsUrl = Field(description="Where the organizer announces the next edition")
    country: CountryCode | None = Field(default=None, description="Where it is held, if fixed")
    place: ShortText | None = None
    usually: ShortText | None = Field(default=None, description="When past editions ran")
    note: ShortText | None = None
    checked: date | None = Field(default=None, description="Last day the page was read")
    found: ShortText | None = Field(default=None, description="What that reading showed")

    @model_validator(mode="after")
    def _a_result_needs_a_date(self) -> Self:
        if self.found and self.checked is None:
            raise ValueError("found is set but checked is not")
        return self

    def is_due(self, today: date) -> bool:
        return self.checked is None or today - self.checked >= REVIEW_EVERY


class Watchlist(StrictModel):
    events: list[WatchedEvent] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique(self) -> Self:
        names = [entry.name.casefold() for entry in self.events]
        if len(set(names)) != len(names):
            raise ValueError("an event is listed more than once")
        return self

    def due(self, today: date) -> list[WatchedEvent]:
        """Entries to read again, never-read first, then the ones read longest ago."""
        return sorted(
            (entry for entry in self.events if entry.is_due(today)),
            key=lambda entry: (entry.checked or date.min, entry.name.casefold()),
        )


def load_watchlist(path: Path) -> Watchlist:
    if not path.exists():
        return Watchlist()
    return Watchlist.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
