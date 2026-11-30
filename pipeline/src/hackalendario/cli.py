"""Command line entry point: ``hackalendario <command>``."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC, datetime

from hackalendario.paths import RepoPaths, find_repo_root
from hackalendario.run import run_pipeline
from hackalendario.schema import render_labels, render_schema
from hackalendario.validate import validate_repo
from hackalendario.watchlist import load_watchlist


def _cmd_validate(paths: RepoPaths, _args: argparse.Namespace) -> int:
    problems = validate_repo(paths)
    if problems:
        for problem in problems:
            print(f"ERROR {problem}", file=sys.stderr)
        return 1
    print("OK data/ and config/ are valid")
    return 0


def _cmd_run(paths: RepoPaths, _args: argparse.Namespace) -> int:
    report = run_pipeline(paths, datetime.now(UTC).replace(microsecond=0))
    for name, info in report.sources.items():
        if info["status"] == "ok":
            print(f"{name}: {info['collected']} collected, {len(info['skipped'])} skipped")
            for line in info["skipped"]:
                print(f"  skipped: {line}")
        else:
            print(f"ERROR {name}: {info['error']}", file=sys.stderr)
            if os.environ.get("GITHUB_ACTIONS") == "true":
                # Shows up as a warning on the run page, so a failing source is not missed
                # while the other sources keep the run green.
                print(f"::warning title=Source failed: {name}::{info['error']}")
    print(f"catalog: {report.active} active, {report.added} new, {report.archived} archived")
    if report.withdrawn:
        print(f"withdrawn: {report.withdrawn} events from sources that are switched off")
    print(f"added by hand: {report.curated} events")
    for event_id in report.curated_finished:
        print(f"  over, can be removed from config/events.yaml: {event_id}")
    print(f"checked by hand: {report.verified} events")
    for event_id in report.verified_unused:
        print(f"  no longer in the catalog, can be removed from config/verified.yaml: {event_id}")
    if not report.ok:
        print("ERROR every enabled source failed", file=sys.stderr)
        return 1
    return 0


def _cmd_watchlist(paths: RepoPaths, _args: argparse.Namespace) -> int:
    """List the recurring events whose page is due for another look."""
    watchlist = load_watchlist(paths.watchlist)
    due = watchlist.due(datetime.now(UTC).date())
    print(f"{len(due)} of {len(watchlist.events)} recurring events are due for a look")
    for entry in due:
        last = f"last read {entry.checked}" if entry.checked else "never read"
        print(f"- {entry.name} ({last})")
        print(f"  {entry.url}")
        if entry.usually:
            print(f"  usually: {entry.usually}")
    return 0


def _cmd_schema(paths: RepoPaths, args: argparse.Namespace) -> int:
    generated = {paths.schema: render_schema(), paths.labels: render_labels(paths)}
    if args.check:
        stale = [
            path
            for path, rendered in generated.items()
            if not path.exists() or path.read_text(encoding="utf-8") != rendered
        ]
        for path in stale:
            print(
                f"ERROR {path.relative_to(paths.root)} is out of date; run 'hackalendario schema'",
                file=sys.stderr,
            )
        if not stale:
            print("OK schema and labels are up to date")
        return 1 if stale else 0
    for path, rendered in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered, encoding="utf-8")
        print(f"wrote {path.relative_to(paths.root)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hackalendario", description="Hackalendario data pipeline"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate data/ and config/")
    validate.set_defaults(handler=_cmd_validate)

    run = commands.add_parser("run", help="collect enabled sources and rewrite data/")
    run.set_defaults(handler=_cmd_run)

    watchlist = commands.add_parser("watchlist", help="list recurring events due for a look")
    watchlist.set_defaults(handler=_cmd_watchlist)

    schema = commands.add_parser("schema", help="write the JSON Schema of the catalog")
    schema.add_argument("--check", action="store_true", help="fail if the file is out of date")
    schema.set_defaults(handler=_cmd_schema)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = RepoPaths(find_repo_root())
    return args.handler(paths, args)


if __name__ == "__main__":
    raise SystemExit(main())
