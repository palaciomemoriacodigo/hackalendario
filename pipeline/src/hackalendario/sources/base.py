"""Contract every collector follows.

Rules shared by all collectors (see ``docs/SOURCES.md``):

* one pass per day, with pauses between requests;
* an honest ``User-Agent`` that names the project and links to the repository;
* ``robots.txt`` is respected, and a source can be switched off in ``config/sources.yaml``;
* only facts are kept (title, dates, prize, tags, location) plus the link to the source page.

A collector is split in two so that everything except the download can be tested offline:
``fetch`` talks to the network, ``parse`` is a pure function of the downloaded bytes.
"""

from __future__ import annotations

import hashlib
import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, ClassVar

import pycountry

from hackalendario.http import polite_get
from hackalendario.models import Event


@dataclass
class ParseResult:
    events: list[Event] = field(default_factory=list)
    #: One human-readable line per listing that could not be turned into an event.
    skipped: list[str] = field(default_factory=list)


class Source(ABC):
    """A platform that lists events."""

    #: Slug used in event ids (``<name>:<id at the source>``) and in ``config/sources.yaml``.
    name: ClassVar[str]
    #: The single URL this collector reads.
    url: ClassVar[str]

    def fetch(self) -> bytes:
        """Download the listing. Network access happens only here."""
        return polite_get(self.url)

    @abstractmethod
    def parse(self, payload: bytes, *, seen_at: datetime) -> ParseResult:
        """Turn the downloaded listing into validated events."""


def content_hash(fields: dict[str, Any]) -> str:
    """Stable fingerprint of the facts of an event, to notice when they change."""
    canonical = json.dumps(fields, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


_NO_PRIZE = frozenset({"tba", "—", "-", "", "n/a"})
_CURRENCIES = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}
_NUMBER = r"(?P<number>\d[\d,]*(?:\.\d+)?)"
#: "$50,000", "€9,000 in prizes", "$60K in prizes"
_SYMBOL_AMOUNT = re.compile(rf"^(?P<symbol>[$€£₹])\s?{_NUMBER}(?P<kilo>[kK])?(?![\d.])")
#: "50,000 Usd": the whole text is an amount followed by an ISO 4217 code, in any casing.
_CODE_AMOUNT = re.compile(rf"^{_NUMBER}\s(?P<code>[A-Za-z]{{3}})$")


def parse_prize(text: Any) -> dict[str, Any]:
    """Prize as published: the text, plus the amount when the text states one unambiguously.

    An amount is read only from a leading currency symbol or from a text that is exactly an
    amount and a real ISO 4217 code. Anything else stays as text.
    """
    if not isinstance(text, str) or text.strip().lower() in _NO_PRIZE:
        return {}
    text = text.strip()
    prize: dict[str, Any] = {"note": text[:200]}
    by_symbol = _SYMBOL_AMOUNT.match(text)
    by_code = _CODE_AMOUNT.match(text)
    if by_symbol:
        value = float(by_symbol["number"].replace(",", ""))
        value *= 1000 if by_symbol["kilo"] else 1
        currency = _CURRENCIES[by_symbol["symbol"]]
    elif by_code and pycountry.currencies.get(alpha_3=by_code["code"].upper()):
        value = float(by_code["number"].replace(",", ""))
        currency = by_code["code"].upper()
        prize["note"] = f"{by_code['number']} {currency}"
    else:
        return prize
    prize["amount_original"] = value
    prize["currency"] = currency
    if currency == "USD":
        prize["amount_usd"] = value
    return prize
