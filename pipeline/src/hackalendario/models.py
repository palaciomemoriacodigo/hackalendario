"""Normalized data model for Hackalendario.

Every event, whatever platform it comes from, ends up as one :class:`Event`.
The model is deliberately strict:

* unknown fields are rejected, so a typo in a collector fails loudly;
* text fields are plain text only (no markup), because everything here is
  rendered on a public website;
* links must be ``https``;
* "we do not know" is always an explicit value (``unknown``), never a guess.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    AnyUrl,
    BaseModel,
    ConfigDict,
    Field,
    UrlConstraints,
    model_validator,
)

SCHEMA_VERSION = 1

# --------------------------------------------------------------------------- #
# Reusable constrained types
# --------------------------------------------------------------------------- #

_MARKUP = re.compile(r"<\s*[a-zA-Z/!?]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _plain_text(value: str) -> str:
    """Reject anything that looks like markup or contains control characters."""
    if _MARKUP.search(value):
        raise ValueError("must be plain text, markup is not allowed")
    if _CONTROL.search(value):
        raise ValueError("must not contain control characters")
    return value


def _aware_utc(value: datetime) -> datetime:
    """Require a timezone and normalize to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("datetime must include a timezone")
    return value.astimezone(UTC)


PlainText = Annotated[str, AfterValidator(_plain_text)]
ShortText = Annotated[PlainText, Field(min_length=1, max_length=200)]
HttpsUrl = Annotated[AnyUrl, UrlConstraints(allowed_schemes=["https"], host_required=True)]
UtcDatetime = Annotated[datetime, AfterValidator(_aware_utc)]
CountryCode = Annotated[str, Field(pattern=r"^[A-Z]{2}$", description="ISO 3166-1 alpha-2")]
LanguageCode = Annotated[str, Field(pattern=r"^[a-z]{2}$", description="ISO 639-1")]
CurrencyCode = Annotated[str, Field(pattern=r"^[A-Z]{3}$", description="ISO 4217")]
Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=60)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, validate_assignment=True)


# --------------------------------------------------------------------------- #
# Enumerations
# --------------------------------------------------------------------------- #


class EventType(StrEnum):
    HACKATHON = "hackathon"
    DATA_COMPETITION = "data_competition"
    SCIENCE_CHALLENGE = "science_challenge"
    BOUNTY = "bounty"
    IDEATHON = "ideathon"


class EventFormat(StrEnum):
    ONLINE = "online"
    IN_PERSON = "in_person"
    HYBRID = "hybrid"
    UNKNOWN = "unknown"


class TriState(StrEnum):
    """A yes/no fact that sources frequently do not publish."""

    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


class RegistrationStatus(StrEnum):
    """Whether new entrants are still admitted, when someone has read it on the event's page.

    No source publishes it, so it is set by hand and otherwise stays unknown. A deadline that
    has passed is a different thing: the site works that out from the dates.
    """

    OPEN = "open"
    WAITLIST = "waitlist"
    CLOSED = "closed"
    UNKNOWN = "unknown"


class FeeStatus(StrEnum):
    FREE = "free"
    PAID = "paid"
    UNKNOWN = "unknown"


class RequirementStatus(StrEnum):
    """Whether taking part needs anything paid besides the entry fee."""

    NONE = "none"
    SOME = "some"
    UNKNOWN = "unknown"


class PaidRequirementKind(StrEnum):
    TOOL = "tool"
    API = "api"
    CLOUD = "cloud"
    HARDWARE = "hardware"
    TRAVEL = "travel"
    OTHER = "other"


class Audience(StrEnum):
    """Who may take part. An event can list several."""

    ANYONE = "anyone"
    #: Students, when the source does not say of which level.
    STUDENTS = "students"
    UNIVERSITY_STUDENTS = "university_students"
    HIGH_SCHOOL_STUDENTS = "high_school_students"
    PROFESSIONALS = "professionals"
    RESEARCHERS = "researchers"
    STARTUPS = "startups"
    INVITE_ONLY = "invite_only"


class Continent(StrEnum):
    AFRICA = "AF"
    ANTARCTICA = "AN"
    ASIA = "AS"
    EUROPE = "EU"
    NORTH_AMERICA = "NA"
    OCEANIA = "OC"
    SOUTH_AMERICA = "SA"


# --------------------------------------------------------------------------- #
# Building blocks
# --------------------------------------------------------------------------- #


class SourceRef(StrictModel):
    """One platform where the event is listed."""

    name: Slug
    url: HttpsUrl
    source_id: Annotated[str, Field(min_length=1, max_length=120)] | None = None


class Location(StrictModel):
    city: ShortText | None = None
    region: ShortText | None = None
    country: CountryCode | None = None
    continent: Continent | None = None
    lat: Annotated[float, Field(ge=-90, le=90)] | None = None
    lon: Annotated[float, Field(ge=-180, le=180)] | None = None

    @model_validator(mode="after")
    def _coordinates_come_in_pairs(self) -> Self:
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat and lon must be given together")
        return self


class EventDates(StrictModel):
    """All instants are stored in UTC; ``timezone`` keeps the organizer's zone."""

    registration_opens: UtcDatetime | None = None
    registration_deadline: UtcDatetime | None = None
    starts_at: UtcDatetime | None = None
    submission_deadline: UtcDatetime | None = None
    ends_at: UtcDatetime | None = None
    timezone: Annotated[str, Field(max_length=64, description="IANA zone name")] | None = None

    @model_validator(mode="after")
    def _chronological(self) -> Self:
        if self.starts_at and self.ends_at and self.ends_at < self.starts_at:
            raise ValueError("ends_at is before starts_at")
        return self


class Prize(StrictModel):
    amount_usd: Annotated[float, Field(ge=0)] | None = None
    amount_original: Annotated[float, Field(ge=0)] | None = None
    currency: CurrencyCode | None = None
    cash: TriState = TriState.UNKNOWN
    note: ShortText | None = None


class EntryFee(StrictModel):
    """What it costs to register."""

    status: FeeStatus = FeeStatus.UNKNOWN
    amount: Annotated[float, Field(gt=0)] | None = None
    currency: CurrencyCode | None = None
    note: ShortText | None = None

    @model_validator(mode="after")
    def _amount_only_when_paid(self) -> Self:
        if self.amount is not None and self.status is not FeeStatus.PAID:
            raise ValueError("amount is only allowed when status is 'paid'")
        if self.amount is not None and self.currency is None:
            raise ValueError("currency is required when amount is given")
        return self


class PaidRequirement(StrictModel):
    """Something paid that taking part needs besides the entry fee."""

    kind: PaidRequirementKind
    name: ShortText
    note: ShortText | None = None


class Cost(StrictModel):
    """Everything that can cost money. Unknown stays unknown."""

    entry_fee: EntryFee = Field(default_factory=EntryFee)
    paid_requirements_status: RequirementStatus = RequirementStatus.UNKNOWN
    paid_requirements: list[PaidRequirement] = Field(default_factory=list)

    @model_validator(mode="after")
    def _status_matches_list(self) -> Self:
        has_items = bool(self.paid_requirements)
        if has_items != (self.paid_requirements_status is RequirementStatus.SOME):
            raise ValueError("paid_requirements must be listed if and only if status is 'some'")
        return self


class Eligibility(StrictModel):
    """Who may take part. An empty ``audiences`` list means "not confirmed"."""

    audiences: list[Audience] = Field(default_factory=list)
    countries_allowed: list[CountryCode] = Field(default_factory=list)
    countries_excluded: list[CountryCode] = Field(default_factory=list)
    min_age: Annotated[int, Field(ge=0, le=120)] | None = None
    note: ShortText | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if len(set(self.audiences)) != len(self.audiences):
            raise ValueError("audiences must not repeat")
        if Audience.ANYONE in self.audiences and len(self.audiences) > 1:
            raise ValueError("'anyone' cannot be combined with other audiences")
        if set(self.countries_allowed) & set(self.countries_excluded):
            raise ValueError("a country cannot be both allowed and excluded")
        return self


class Team(StrictModel):
    solo_allowed: TriState = TriState.UNKNOWN
    min_size: Annotated[int, Field(ge=1, le=100)] | None = None
    max_size: Annotated[int, Field(ge=1, le=100)] | None = None

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.min_size and self.max_size and self.max_size < self.min_size:
            raise ValueError("max_size is smaller than min_size")
        if self.solo_allowed is TriState.YES and self.min_size and self.min_size > 1:
            raise ValueError("solo_allowed is 'yes' but min_size is above 1")
        return self


class Verification(StrictModel):
    """A maintainer read the event's own website and recorded what it states.

    Present only on events listed in ``config/verified.yaml``.
    """

    checked: date
    url: HttpsUrl = Field(description="Page of the event where the facts are stated")


# --------------------------------------------------------------------------- #
# Event and catalog
# --------------------------------------------------------------------------- #


class Event(StrictModel):
    id: Annotated[
        str,
        Field(
            pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*:[A-Za-z0-9._-]{1,120}$",
            description="Stable identifier: '<source>:<id at the source>'",
        ),
    ]
    title: Annotated[PlainText, Field(min_length=1, max_length=160)]
    organizer: ShortText | None = None
    summary: ShortText | None = None
    url: HttpsUrl = Field(
        description="Page of the event: the official one when the source gives it"
    )
    sources: Annotated[list[SourceRef], Field(min_length=1)]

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
    participants: Annotated[int, Field(ge=0)] | None = None
    verified: Verification | None = None

    themes: list[Slug] = Field(default_factory=list, description="Slugs from config/themes.yaml")
    tech: list[Slug] = Field(default_factory=list, description="Slugs from config/tech.yaml")
    languages: list[LanguageCode] = Field(default_factory=list)
    source_tags: list[ShortText] = Field(default_factory=list, description="Tags as published")

    first_seen: UtcDatetime
    last_seen: UtcDatetime
    content_hash: Annotated[str, Field(pattern=r"^[a-f0-9]{16,64}$")]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.last_seen < self.first_seen:
            raise ValueError("last_seen is before first_seen")
        for name in ("themes", "tech", "languages"):
            values = getattr(self, name)
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must not repeat")
        return self


class Catalog(StrictModel):
    """The file the website loads: ``data/hackathons.json``."""

    schema_version: int = SCHEMA_VERSION
    generated_at: UtcDatetime
    count: Annotated[int, Field(ge=0)]
    events: list[Event]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema_version {self.schema_version}")
        if self.count != len(self.events):
            raise ValueError("count does not match the number of events")
        ids = [event.id for event in self.events]
        if len(set(ids)) != len(ids):
            raise ValueError("event ids must be unique")
        return self
