# Hackalendario pipeline

Python package that collects, normalizes, validates and publishes the Hackalendario catalog.

```bash
cd pipeline
uv sync                      # install
uv run hackalendario validate    # validate data/ and config/ against the schema
uv run hackalendario schema      # regenerate schema/hackathon.schema.json
uv run pytest                # tests
uv run ruff check . && uv run ruff format --check .
```

Phase 0 ships the data model, the JSON Schema export and the validators.
Collectors (`hackalendario.sources`) arrive in phase 1; see `docs/SOURCES.md`.
