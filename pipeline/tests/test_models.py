from __future__ import annotations

from datetime import UTC
from typing import Any

import pytest
from pydantic import ValidationError

from hackalendario.models import (
    Audience,
    Catalog,
    Event,
    FeeStatus,
    RequirementStatus,
    TriState,
)


def test_sample_catalog_is_valid(catalog_data: dict[str, Any]) -> None:
    catalog = Catalog.model_validate(catalog_data)
    assert catalog.count == 3
    assert {event.type.value for event in catalog.events} == {"hackathon", "science_challenge"}


def test_datetimes_are_normalized_to_utc(event_data: dict[str, Any]) -> None:
    event = Event.model_validate(event_data)
    assert event.dates.starts_at is not None
    assert event.dates.starts_at.tzinfo is UTC
    assert event.dates.starts_at.hour == 8  # 09:00 in Madrid (UTC+1) is 08:00 UTC


def test_naive_datetime_is_rejected(event_data: dict[str, Any]) -> None:
    event_data["dates"]["starts_at"] = "2027-01-16T09:00:00"
    with pytest.raises(ValidationError, match="timezone"):
        Event.model_validate(event_data)


def test_unknown_is_the_default_for_what_sources_do_not_publish(
    catalog_data: dict[str, Any],
) -> None:
    bare = Event.model_validate(catalog_data["events"][2])
    assert bare.cost.entry_fee.status is FeeStatus.UNKNOWN
    assert bare.cost.paid_requirements_status is RequirementStatus.UNKNOWN
    assert bare.eligibility.audiences == []
    assert bare.team.solo_allowed is TriState.UNKNOWN
    assert bare.beginner_friendly is TriState.UNKNOWN


@pytest.mark.parametrize(
    "field,value",
    [
        ("title", "Hack <script>alert(1)</script>"),
        ("summary", "Great <b>prizes</b>"),
        ("organizer", "<img src=x onerror=alert(1)>"),
        ("title", "Bell\x07character"),
    ],
)
def test_markup_and_control_characters_are_rejected(
    event_data: dict[str, Any], field: str, value: str
) -> None:
    event_data[field] = value
    with pytest.raises(ValidationError):
        Event.model_validate(event_data)


def test_comparison_signs_in_plain_text_are_allowed(event_data: dict[str, Any]) -> None:
    event_data["summary"] = "Teams of size < 5, prize > 1000 EUR"
    assert Event.model_validate(event_data).summary == "Teams of size < 5, prize > 1000 EUR"


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org/insecure",
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "ftp://example.org/file",
        "//example.org/protocol-relative",
    ],
)
def test_only_https_links_are_accepted(event_data: dict[str, Any], url: str) -> None:
    event_data["url"] = url
    with pytest.raises(ValidationError):
        Event.model_validate(event_data)


def test_unknown_fields_are_rejected(event_data: dict[str, Any]) -> None:
    event_data["html_description"] = "anything"
    with pytest.raises(ValidationError, match="html_description"):
        Event.model_validate(event_data)


def test_fee_amount_requires_paid_status(event_data: dict[str, Any]) -> None:
    event_data["cost"]["entry_fee"] = {"status": "free", "amount": 10, "currency": "EUR"}
    with pytest.raises(ValidationError, match="only allowed when status is 'paid'"):
        Event.model_validate(event_data)


def test_fee_amount_requires_currency(event_data: dict[str, Any]) -> None:
    event_data["cost"]["entry_fee"] = {"status": "paid", "amount": 10}
    with pytest.raises(ValidationError, match="currency is required"):
        Event.model_validate(event_data)


def test_paid_requirements_must_match_their_status(event_data: dict[str, Any]) -> None:
    event_data["cost"]["paid_requirements_status"] = "some"
    with pytest.raises(ValidationError, match="if and only if"):
        Event.model_validate(event_data)

    event_data["cost"]["paid_requirements_status"] = "none"
    event_data["cost"]["paid_requirements"] = [{"kind": "api", "name": "Paid LLM API"}]
    with pytest.raises(ValidationError, match="if and only if"):
        Event.model_validate(event_data)


def test_anyone_cannot_be_combined_with_a_restricted_audience(
    event_data: dict[str, Any],
) -> None:
    event_data["eligibility"]["audiences"] = ["anyone", "university_students"]
    with pytest.raises(ValidationError, match="cannot be combined"):
        Event.model_validate(event_data)


def test_restricted_audiences_are_kept_as_labels(catalog_data: dict[str, Any]) -> None:
    campus = Event.model_validate(catalog_data["events"][1])
    assert campus.eligibility.audiences == [Audience.UNIVERSITY_STUDENTS]
    assert campus.eligibility.countries_allowed == ["ES"]
    assert campus.team.solo_allowed is TriState.NO


def test_solo_allowed_contradicting_team_size_is_rejected(event_data: dict[str, Any]) -> None:
    event_data["team"] = {"solo_allowed": "yes", "min_size": 2}
    with pytest.raises(ValidationError, match="min_size is above 1"):
        Event.model_validate(event_data)


def test_end_before_start_is_rejected(event_data: dict[str, Any]) -> None:
    event_data["dates"]["ends_at"] = "2027-01-15T20:00:00+01:00"
    with pytest.raises(ValidationError, match="before starts_at"):
        Event.model_validate(event_data)


def test_catalog_count_must_match(catalog_data: dict[str, Any]) -> None:
    catalog_data["count"] = 2
    with pytest.raises(ValidationError, match="count does not match"):
        Catalog.model_validate(catalog_data)


def test_catalog_ids_must_be_unique(catalog_data: dict[str, Any]) -> None:
    catalog_data["events"][1]["id"] = catalog_data["events"][0]["id"]
    with pytest.raises(ValidationError, match="unique"):
        Catalog.model_validate(catalog_data)
