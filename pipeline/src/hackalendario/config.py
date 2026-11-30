"""``config/sources.yaml``: which sources may be collected."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Self

import yaml
from pydantic import model_validator

from hackalendario.models import Slug, StrictModel


class ReviewStatus(StrEnum):
    CLEAR = "clear"
    UNCLEAR = "unclear"
    FORBIDDEN = "forbidden"
    PENDING = "pending"


class SourceConfig(StrictModel):
    enabled: bool = False
    status: ReviewStatus = ReviewStatus.PENDING
    terms_reviewed: date | None = None

    @model_validator(mode="after")
    def _only_clear_sources_can_be_enabled(self) -> Self:
        if self.enabled and self.status is not ReviewStatus.CLEAR:
            raise ValueError("a source can only be enabled when its review status is 'clear'")
        if self.enabled and self.terms_reviewed is None:
            raise ValueError("a source can only be enabled with a terms_reviewed date")
        return self


class SourcesConfig(StrictModel):
    sources: dict[Slug, SourceConfig]

    @property
    def enabled(self) -> list[str]:
        return sorted(name for name, source in self.sources.items() if source.enabled)


def load_sources(path: Path) -> SourcesConfig:
    with path.open(encoding="utf-8") as handle:
        return SourcesConfig.model_validate(yaml.safe_load(handle))
