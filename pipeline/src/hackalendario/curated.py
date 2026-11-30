"""Events added by hand from their own website: ``config/events.yaml``.

The sources cover few events in Spain, the audience this catalog is for. A maintainer who
learns of an event opens its website and writes the entry: what it is, when, where, what it
costs and who may enter, with the day the page was read. As with ``config/verified.yaml``,
nothing is collected by a program and only facts are written down.

An entry may name listings it ``replaces``: when a source shows the same event with data its
organizer contradicts (a wrong date, an old edition), the source's listing is dropped.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Self

import yaml
from pydantic import Field, model_validator

from hackalendario.models import (
    Cost,
    Eligibility,
    Event,
    EventDates,
    EventFormat,
    EventType,
    HttpsUrl,
    LanguageCode,
    Location,
    PlainText,
    Prize,
    RegistrationStatus,
    ShortText,
    StrictModel,
    Team,
    TriState,
    Verification,
)
from hackalendario.sources.base import content_hash

#: Name these events carry in ``sources``; it also wins when a source lists the same event.
CURATED = "curated"

EventId = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*:[A-Za-z0-9._-]{1,120}$")]


class CuratedEvent(StrictModel):
    id: Annotated[str, Field(pattern=r"^curated:[a-z0-9]+(?:-[a-z0-9]+)*$")]
    checked: date
    replaces: list[EventId] = Field(default_factory=list)

    title: Annotated[PlainText, Field(min_length=1, max_length=160)]
    organizer: ShortText | None = None
    summary: ShortText | None = None
    url: HttpsUrl = Field(description="The event's own website, where the facts were read")
    type: EventType
    format: EventFormat = EventFormat.UNKNOWN
    location: Location = Field(default_factory=Location)
    dates: EventDates = Field(default_factory=EventDates)
    prize: Prize = Field(default_factory=Prize)
    cost: Cost = Field(default_factory=Cost)
    eligibility: Eligibility = Field(default_factory=Eligibility)
    team: Team = Field(default_factory=Team)
    beginner_friendly: TriState = TriState.UNKNOWN
    registration: RegistrationStatus = RegistrationStatus.UNKNOWN
    languages: list[LanguageCode] = Field(default_factory=list)
    source_tags: list[ShortText] = Field(default_factory=list)

    def verification(self) -> Verification:
        return Verification(checked=self.checked, url=self.url)

    def to_event(self, seen_at: datetime) -> Event:
        facts = self.model_dump(mode="json", exclude={"checked", "replaces"}, exclude_none=True)
        return Event.model_validate(
            {
                **facts,
                "sources": [
                    {"name": CURATED, "url": facts["url"], "source_id": self.id.split(":", 1)[1]}
                ],
                "verified": self.verification().model_dump(mode="json"),
                "first_seen": seen_at,
                "last_seen": seen_at,
                "content_hash": content_hash(facts),
            }
        )


class CuratedFile(StrictModel):
    events: list[CuratedEvent] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique(self) -> Self:
        ids = [entry.id for entry in self.events]
        if len(set(ids)) != len(ids):
            raise ValueError("an event is listed more than once")
        return self

    @property
    def replaced(self) -> set[str]:
        return {event_id for entry in self.events for event_id in entry.replaces}


def load_curated(path: Path) -> CuratedFile:
    """Read the file; a missing file means no event has been added by hand."""
    if not path.exists():
        return CuratedFile()
    return CuratedFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
