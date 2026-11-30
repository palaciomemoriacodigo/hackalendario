"""Collectors, one module per platform."""

from __future__ import annotations

from hackalendario.sources.base import ParseResult, Source
from hackalendario.sources.dev_events import DevEventsSource
from hackalendario.sources.hackhq import HackHQSource

#: Every collector that exists, by the slug used in ``config/sources.yaml``.
#: The order is also the priority when two sources list the same event: the first one wins.
REGISTRY: dict[str, type[Source]] = {
    HackHQSource.name: HackHQSource,
    DevEventsSource.name: DevEventsSource,
}

__all__ = ["REGISTRY", "ParseResult", "Source"]
