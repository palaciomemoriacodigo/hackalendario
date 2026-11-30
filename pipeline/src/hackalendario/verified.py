"""Facts checked by hand on an event's own website: ``config/verified.yaml``.

No source publishes what most events cost or who may enter them. A maintainer reads the
event's own page and writes down what it states, with the address of that page and the date.
Nothing here is collected by a program, and nothing is deduced: a fact the page does not
state is simply left out and stays unknown.

A checked fact replaces what a source says about the same field, because the event's own
page is the better witness. Fields the entry does not mention keep the source's value.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Annotated, Any, Self

import yaml
from pydantic import Field, model_validator

from hackalendario.models import (
    Cost,
    Eligibility,
    Event,
    HttpsUrl,
    RegistrationStatus,
    ShortText,
    StrictModel,
    Team,
    TriState,
    Verification,
)

_FACTS = ("cost", "eligibility", "team", "beginner_friendly", "registration")


class VerifiedEvent(StrictModel):
    id: Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*:[A-Za-z0-9._-]{1,120}$")]
    title: ShortText = Field(description="For people reading the file; not used to match")
    checked: date
    url: HttpsUrl = Field(description="Page of the event where the facts are stated")
    cost: Cost | None = None
    eligibility: Eligibility | None = None
    team: Team | None = None
    beginner_friendly: TriState | None = None
    registration: RegistrationStatus | None = None

    @model_validator(mode="after")
    def _states_something(self) -> Self:
        if not any(name in self.model_fields_set for name in _FACTS):
            raise ValueError("an entry must state at least one fact")
        return self

    def facts(self) -> dict[str, Any]:
        """Only what the entry states, so defaults never overwrite a source's value."""
        return self.model_dump(mode="json", include=set(_FACTS), exclude_unset=True)


class VerifiedFile(StrictModel):
    events: list[VerifiedEvent] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique(self) -> Self:
        ids = [entry.id for entry in self.events]
        if len(set(ids)) != len(ids):
            raise ValueError("an event is listed more than once")
        return self


def load_verified(path: Path) -> VerifiedFile:
    """Read the file; a missing file means nothing has been checked yet."""
    if not path.exists():
        return VerifiedFile()
    return VerifiedFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})


def _overlay(base: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in facts.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _overlay(merged[key], value)
        else:
            merged[key] = value
    return merged


def apply_verified(events: list[Event], verified: VerifiedFile) -> tuple[list[Event], list[str]]:
    """Return the events with their checked facts, and the ids that matched no event.

    An event that is no longer in the file loses its mark: ``verified`` is rebuilt on every run.
    """
    by_id = {entry.id: entry for entry in verified.events}
    result: list[Event] = []
    for event in events:
        entry = by_id.pop(event.id, None)
        data = event.model_dump(mode="json", exclude_none=True)
        data.pop("verified", None)
        if entry is not None:
            data = _overlay(data, entry.facts())
            data["verified"] = Verification(checked=entry.checked, url=entry.url).model_dump(
                mode="json"
            )
        result.append(Event.model_validate(data))
    return result, sorted(by_id)
