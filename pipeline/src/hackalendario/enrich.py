"""Deterministic enrichment: topics and technologies from tags and titles.

Only themes and technologies are derived. Cost, eligibility and solo participation are never
inferred: if the source does not state them they stay unknown.
"""

from __future__ import annotations

import re

from hackalendario.models import Event
from hackalendario.taxonomy import Taxonomy

# Short synonyms ("AI", "SQL", "IoT") are matched in titles with their exact capitalization;
# longer ones ignore case. Both must stand as whole words.
_SHORT = 3


def _matches_title(synonym: str, title: str) -> bool:
    flags = 0 if len(synonym) <= _SHORT else re.IGNORECASE
    return re.search(rf"(?<![\w]){re.escape(synonym)}(?![\w])", title, flags) is not None


def classify(title: str, tags: list[str], taxonomy: Taxonomy) -> list[str]:
    """Slugs whose name or synonyms equal a tag, or appear as whole words in the title."""
    folded_tags = {tag.casefold() for tag in tags}
    found = []
    for term in taxonomy.terms:
        names = [term.en, term.es, *term.synonyms]
        if any(name.casefold() in folded_tags for name in names) or any(
            _matches_title(synonym, title) for synonym in term.synonyms
        ):
            found.append(term.slug)
    return found


def enrich(event: Event, themes: Taxonomy, tech: Taxonomy) -> Event:
    """Return a copy of the event with ``themes`` and ``tech`` filled from the vocabularies."""
    return event.model_copy(
        update={
            "themes": classify(event.title, event.source_tags, themes),
            "tech": classify(event.title, event.source_tags, tech),
        }
    )
