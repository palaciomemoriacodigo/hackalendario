"""The list of recurring events to look at again."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from hackalendario.cli import main
from hackalendario.paths import RepoPaths
from hackalendario.validate import validate_repo
from hackalendario.watchlist import WatchedEvent, Watchlist, load_watchlist

TODAY = date(2026, 11, 30)


def _entry(**changes: Any) -> dict[str, Any]:
    return {"name": "Sample Hack", "url": "https://example.org/", **changes}


def test_committed_file_is_valid(repo_root: Path) -> None:
    watchlist = load_watchlist(RepoPaths(repo_root).watchlist)
    assert len(watchlist.events) > 10
    assert any(entry.country == "ES" for entry in watchlist.events)
    for entry in watchlist.events:
        assert entry.checked is None or entry.checked <= date.today()


def test_missing_file_is_an_empty_list(tmp_path: Path) -> None:
    assert load_watchlist(tmp_path / "watchlist.yaml").events == []


@pytest.mark.parametrize(
    "entry",
    [
        _entry(url="http://example.org/"),  # not https
        _entry(name="<i>Sample</i>"),  # markup
        _entry(found="Nothing announced"),  # a result without the day it was read
        _entry(country="Spain"),  # not a country code
        _entry(surprise=1),  # unknown field
    ],
)
def test_bad_entries_are_rejected(entry: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        WatchedEvent.model_validate(entry)


def test_an_event_cannot_be_listed_twice() -> None:
    with pytest.raises(ValidationError):
        Watchlist.model_validate({"events": [_entry(), _entry(name="sample hack")]})


def test_due_lists_never_read_first_then_the_oldest() -> None:
    watchlist = Watchlist.model_validate(
        {
            "events": [
                _entry(name="Read last week", checked="2026-11-23"),
                _entry(name="Read in September", checked="2026-09-15"),
                _entry(name="Never read"),
                _entry(name="Read a month ago", checked="2026-10-31"),
            ]
        }
    )
    assert [entry.name for entry in watchlist.due(TODAY)] == [
        "Never read",
        "Read in September",
        "Read a month ago",
    ]


def test_command_prints_what_is_due(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "config" / "watchlist.yaml").write_text(
        """events:
  - name: Never read
    url: https://example.org/never
    usually: Spring
  - name: Read today
    url: https://example.org/today
    checked: 2999-01-01
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("HACKALENDARIO_ROOT", str(tmp_path))
    assert main(["watchlist"]) == 0
    printed = capsys.readouterr().out
    assert "1 of 2 recurring events are due for a look" in printed
    assert "https://example.org/never" in printed
    assert "usually: Spring" in printed
    assert "https://example.org/today" not in printed


def test_a_broken_file_is_reported_by_validate(tmp_path: Path, repo_root: Path) -> None:
    import shutil

    shutil.copytree(repo_root / "config", tmp_path / "config")
    shutil.copytree(repo_root / "data", tmp_path / "data")
    paths = RepoPaths(tmp_path)
    assert validate_repo(paths) == []
    paths.watchlist.write_text("events:\n  - name: Only a name\n", encoding="utf-8")
    problems = validate_repo(paths)
    assert len(problems) == 1
    assert problems[0].startswith("config/watchlist.yaml")
