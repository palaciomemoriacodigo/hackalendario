from __future__ import annotations

import pytest

from hackalendario.sources.base import parse_prize


@pytest.mark.parametrize(
    ("text", "amount", "currency", "usd", "note"),
    [
        ("$50,000", 50000, "USD", 50000, "$50,000"),
        ("$60K in prizes", 60000, "USD", 60000, "$60K in prizes"),
        ("€9,000 in prizes", 9000, "EUR", None, "€9,000 in prizes"),
        ("50,000 Usd", 50000, "USD", 50000, "50,000 USD"),  # amount, then an ISO code
        ("1,500.50 eur", 1500.5, "EUR", None, "1,500.50 EUR"),
    ],
)
def test_amount_is_read_when_the_text_states_it(
    text: str, amount: float, currency: str, usd: float | None, note: str
) -> None:
    prize = parse_prize(text)
    assert (prize["amount_original"], prize["currency"], prize.get("amount_usd")) == (
        amount,
        currency,
        usd,
    )
    assert prize["note"] == note


@pytest.mark.parametrize(
    "text",
    [
        "Swag",
        "500 GPU hours",  # not a currency
        "100 XYZ",  # not an ISO 4217 code
        "3 new laptops",
        "Up to 50,000 USD in credits",  # not exactly an amount
    ],
)
def test_anything_else_stays_as_text(text: str) -> None:
    assert parse_prize(text) == {"note": text}


@pytest.mark.parametrize("text", ["TBA", "", "n/a", None, 5000])
def test_no_prize_published(text: object) -> None:
    assert parse_prize(text) == {}
