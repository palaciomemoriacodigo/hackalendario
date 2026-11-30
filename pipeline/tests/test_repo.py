"""Checks on the files committed to the repository itself."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from hackalendario.cli import main
from hackalendario.paths import RepoPaths
from hackalendario.schema import render_labels, render_schema
from hackalendario.taxonomy import load_taxonomy
from hackalendario.validate import validate_repo


def test_committed_data_and_config_are_valid(repo_root: Path) -> None:
    assert validate_repo(RepoPaths(repo_root)) == []


def test_committed_schema_is_up_to_date(repo_root: Path) -> None:
    paths = RepoPaths(repo_root)
    assert paths.schema.read_text(encoding="utf-8") == render_schema(), "run 'hackalendario schema'"
    assert paths.labels.read_text(encoding="utf-8") == render_labels(paths)


def test_taxonomies_cover_the_plan(repo_root: Path) -> None:
    paths = RepoPaths(repo_root)
    themes = load_taxonomy(paths.themes).slugs
    tech = load_taxonomy(paths.tech).slugs
    assert {"ai-ml", "data", "science", "web3", "health", "climate"} <= themes
    assert {"python", "sql", "javascript", "rust"} <= tech


@pytest.fixture
def scratch_repo(tmp_path: Path, repo_root: Path, catalog_data: dict[str, Any]) -> RepoPaths:
    """A throwaway copy of config/ with the sample catalog as data."""
    shutil.copytree(repo_root / "config", tmp_path / "config")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "hackathons.json").write_text(json.dumps(catalog_data), encoding="utf-8")
    return RepoPaths(tmp_path)


def test_sample_catalog_passes_repo_validation(scratch_repo: RepoPaths) -> None:
    assert validate_repo(scratch_repo) == []


def test_unknown_theme_is_reported(scratch_repo: RepoPaths, catalog_data: dict[str, Any]) -> None:
    catalog_data["events"][0]["themes"] = ["data", "not-a-theme"]
    scratch_repo.catalog.write_text(json.dumps(catalog_data), encoding="utf-8")
    problems = validate_repo(scratch_repo)
    assert len(problems) == 1
    assert "not-a-theme" in problems[0]


def test_broken_json_is_reported_not_raised(scratch_repo: RepoPaths) -> None:
    scratch_repo.catalog.write_text("{ not json", encoding="utf-8")
    problems = validate_repo(scratch_repo)
    assert len(problems) == 1
    assert "hackathons.json" in problems[0]


def test_cli_validate_exit_codes(
    scratch_repo: RepoPaths, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("HACKALENDARIO_ROOT", str(scratch_repo.root))
    assert main(["validate"]) == 0

    scratch_repo.catalog.write_text('{"schema_version": 1}', encoding="utf-8")
    assert main(["validate"]) == 1
    assert "ERROR" in capsys.readouterr().err


def test_cli_schema_write_then_check(
    scratch_repo: RepoPaths, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HACKALENDARIO_ROOT", str(scratch_repo.root))
    assert main(["schema", "--check"]) == 1  # nothing written yet
    assert main(["schema"]) == 0
    assert main(["schema", "--check"]) == 0
