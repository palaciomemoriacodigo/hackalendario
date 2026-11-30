"""Validation of the published catalog and the configuration files."""

from __future__ import annotations

import json

from pydantic import ValidationError

from hackalendario.config import load_sources
from hackalendario.curated import load_curated
from hackalendario.models import Catalog
from hackalendario.paths import RepoPaths
from hackalendario.sources import REGISTRY
from hackalendario.taxonomy import load_taxonomy
from hackalendario.verified import load_verified
from hackalendario.watchlist import load_watchlist


def validate_repo(paths: RepoPaths) -> list[str]:
    """Return a list of human-readable problems; empty means everything is valid."""
    problems: list[str] = []

    taxonomies = {}
    for label, path in (("themes", paths.themes), ("tech", paths.tech)):
        try:
            taxonomies[label] = load_taxonomy(path)
        except (OSError, ValidationError, ValueError) as error:
            problems.append(f"{path.relative_to(paths.root)}: {error}")

    try:
        config = load_sources(paths.sources)
    except (OSError, ValidationError, ValueError) as error:
        problems.append(f"{paths.sources.relative_to(paths.root)}: {error}")
    else:
        problems.extend(
            f"{paths.sources.relative_to(paths.root)}: {name} is enabled but has no collector"
            for name in config.enabled
            if name not in REGISTRY
        )

    try:
        load_curated(paths.curated)
    except (OSError, ValidationError, ValueError) as error:
        problems.append(f"{paths.curated.relative_to(paths.root)}: {error}")

    try:
        load_watchlist(paths.watchlist)
    except (OSError, ValidationError, ValueError) as error:
        problems.append(f"{paths.watchlist.relative_to(paths.root)}: {error}")

    try:
        load_verified(paths.verified)
    except (OSError, ValidationError, ValueError) as error:
        problems.append(f"{paths.verified.relative_to(paths.root)}: {error}")

    try:
        catalog = Catalog.model_validate(json.loads(paths.catalog.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:  # ValidationError and JSONDecodeError are ValueErrors
        problems.append(f"{paths.catalog.relative_to(paths.root)}: {error}")
        return problems

    for event in catalog.events:
        for label in ("themes", "tech"):
            taxonomy = taxonomies.get(label)
            if taxonomy is None:
                continue
            unknown = sorted(set(getattr(event, label)) - taxonomy.slugs)
            if unknown:
                problems.append(f"{event.id}: unknown {label} {unknown}")

    return problems
