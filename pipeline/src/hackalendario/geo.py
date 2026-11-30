"""Country and continent names to the codes used by the data model."""

from __future__ import annotations

import pycountry

from hackalendario.models import Continent

# Everyday names that the ISO database does not list as such.
_COUNTRY_ALIASES = {
    "turkey": "TR",
    "uk": "GB",
    "great britain": "GB",
    "england": "GB",
    "scotland": "GB",
    "wales": "GB",
    "russia": "RU",
    "uae": "AE",
    "the netherlands": "NL",
    "holland": "NL",
    "ivory coast": "CI",
    "south korea": "KR",
    "north korea": "KP",
    "czech republic": "CZ",
    "macau": "MO",
    "laos": "LA",
    "syria": "SY",
    "moldova": "MD",
    "venezuela": "VE",
    "palestine": "PS",
    "kosovo": "XK",
    "usa": "US",
    "u.s.": "US",
    "u.s.a.": "US",
}

_US_STATES = frozenset(
    {
        *("AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN"),
        *("IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV"),
        *("NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN"),
        *("TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC"),
    }
)
_CA_PROVINCES = frozenset(
    ("AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT")
)

_CONTINENTS = {
    "africa": Continent.AFRICA,
    "antarctica": Continent.ANTARCTICA,
    "asia": Continent.ASIA,
    "europe": Continent.EUROPE,
    "north america": Continent.NORTH_AMERICA,
    "oceania": Continent.OCEANIA,
    "australia": Continent.OCEANIA,
    "south america": Continent.SOUTH_AMERICA,
}


def country_code(name: str | None) -> str | None:
    """ISO 3166-1 alpha-2 code for an English country name, or ``None`` if not recognized."""
    if not name:
        return None
    key = name.strip().casefold()
    if key in _COUNTRY_ALIASES:
        return _COUNTRY_ALIASES[key]
    try:
        return pycountry.countries.lookup(name.strip()).alpha_2
    except LookupError:
        return None


def region_country(code: str | None) -> str | None:
    """Country of a two-letter US state or Canadian province code, as written in "City, ST".

    Checked before :func:`country_code`, because "CA" there means California, not Canada.
    """
    if not code:
        return None
    key = code.strip().upper()
    if key in _CA_PROVINCES:
        return "CA"
    if key in _US_STATES:
        return "US"
    return None


def continent_code(name: str | None) -> Continent | None:
    if not name:
        return None
    return _CONTINENTS.get(name.strip().casefold())
