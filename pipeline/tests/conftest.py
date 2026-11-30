from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

from hackalendario.sources import REGISTRY

FIXTURES = Path(__file__).parent / "fixtures"
REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def _sample_catalog() -> dict[str, Any]:
    return json.loads((FIXTURES / "sample_catalog.json").read_text(encoding="utf-8"))


@pytest.fixture
def catalog_data(_sample_catalog: dict[str, Any]) -> dict[str, Any]:
    """A fresh, mutable copy of the sample catalog."""
    return copy.deepcopy(_sample_catalog)


@pytest.fixture
def event_data(catalog_data: dict[str, Any]) -> dict[str, Any]:
    """The first sample event, with every optional block filled in."""
    return catalog_data["events"][0]


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def config_copy(tmp_path: Path) -> Path:
    """A copy of ``config/`` with every collector switched on.

    The runs in these tests exercise all the collectors offline, whichever sources the
    repository happens to enable today.
    """
    shutil.copytree(REPO_ROOT / "config", tmp_path / "config")
    path = tmp_path / "config" / "sources.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    for name in REGISTRY:
        config["sources"][name] = {
            "enabled": True,
            "status": "clear",
            "terms_reviewed": "2026-11-28",
        }
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return tmp_path
