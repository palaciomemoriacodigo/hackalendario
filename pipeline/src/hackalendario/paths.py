"""Locations of the repository folders the pipeline reads and writes."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    """Return the repository root: ``$HACKALENDARIO_ROOT`` or the nearest parent with ``data/``."""
    override = os.environ.get("HACKALENDARIO_ROOT")
    if override:
        return Path(override).resolve()
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / "data").is_dir() and (candidate / "config").is_dir():
            return candidate
    raise FileNotFoundError(
        "repository root not found; run inside the repo or set HACKALENDARIO_ROOT"
    )


@dataclass(frozen=True)
class RepoPaths:
    root: Path

    @property
    def catalog(self) -> Path:
        return self.root / "data" / "hackathons.json"

    @property
    def meta(self) -> Path:
        return self.root / "data" / "meta.json"

    def archive(self, year: int) -> Path:
        return self.root / "data" / "archive" / f"{year}.json"

    @property
    def sources(self) -> Path:
        return self.root / "config" / "sources.yaml"

    @property
    def curated(self) -> Path:
        return self.root / "config" / "events.yaml"

    @property
    def watchlist(self) -> Path:
        return self.root / "config" / "watchlist.yaml"

    @property
    def verified(self) -> Path:
        return self.root / "config" / "verified.yaml"

    @property
    def schema(self) -> Path:
        return self.root / "schema" / "hackathon.schema.json"

    @property
    def labels(self) -> Path:
        return self.root / "schema" / "labels.json"

    @property
    def themes(self) -> Path:
        return self.root / "config" / "themes.yaml"

    @property
    def tech(self) -> Path:
        return self.root / "config" / "tech.yaml"
