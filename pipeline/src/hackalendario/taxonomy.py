"""Controlled vocabularies (themes, technologies) kept as YAML in ``config/``."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Self

import yaml
from pydantic import Field, model_validator

from hackalendario.models import ShortText, Slug, StrictModel


class Term(StrictModel):
    slug: Slug
    es: ShortText
    en: ShortText
    synonyms: list[Annotated[str, Field(min_length=2, max_length=60)]] = Field(default_factory=list)


class Taxonomy(StrictModel):
    terms: Annotated[list[Term], Field(min_length=1)]

    @model_validator(mode="after")
    def _unique(self) -> Self:
        slugs = [term.slug for term in self.terms]
        if len(set(slugs)) != len(slugs):
            raise ValueError("slugs must be unique")
        seen: dict[str, str] = {}
        for term in self.terms:
            for synonym in term.synonyms:
                key = synonym.casefold()
                if key in seen and seen[key] != term.slug:
                    raise ValueError(
                        f"synonym {synonym!r} is used by both {seen[key]!r} and {term.slug!r}"
                    )
                seen[key] = term.slug
        return self

    @property
    def slugs(self) -> frozenset[str]:
        return frozenset(term.slug for term in self.terms)


def load_taxonomy(path: Path) -> Taxonomy:
    with path.open(encoding="utf-8") as handle:
        return Taxonomy.model_validate(yaml.safe_load(handle))
