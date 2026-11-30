"""JSON Schema export of the catalog, published as ``schema/hackathon.schema.json``."""

from __future__ import annotations

import json

from hackalendario.models import Catalog
from hackalendario.paths import RepoPaths
from hackalendario.taxonomy import load_taxonomy


def render_schema() -> str:
    schema = Catalog.model_json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["title"] = "Hackalendario catalog"
    return json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def render_labels(paths: RepoPaths) -> str:
    """Spanish and English names of every theme and technology, for the website."""
    labels = {
        kind: {term.slug: {"es": term.es, "en": term.en} for term in load_taxonomy(path).terms}
        for kind, path in (("themes", paths.themes), ("tech", paths.tech))
    }
    return json.dumps(labels, indent=2, ensure_ascii=False) + "\n"
