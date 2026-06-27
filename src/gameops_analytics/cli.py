from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gameops-analytics",
        description="Generate game telemetry, load SQLite marts, and export analytics reports.",
    )
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run the full analytics pipeline")
    run_parser.add_argument("--project-root", default=".", help="Repository/runtime root. Defaults to current directory.")
    run_parser.add_argument("--players", type=int, default=800, help="Number of synthetic players to generate.")
    run_parser.add_argument("--days", type=int, default=90, help="Number of calendar days to simulate.")
    run_parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible telemetry.")
    run_parser.add_argument("--end-date", default=None, help="Optional ISO date, for example 2026-06-26.")
    run_parser.add_argument("--json", action="store_true", help="Print machine-readable run metadata.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command in {None, "run"}:
        result = run_pipeline(
            Path(args.project_root),
            players=args.players,
            days=args.days,
            seed=args.seed,
            end_date=args.end_date,
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            generated = result["generated"]
            project_root = Path(result["project_root"])
            print("GameOps Analytics pipeline complete")
            print(f"Players: {generated['players']:,}")
            print(f"Sessions: {generated['sessions']:,}")
            print(f"Purchases: {generated['purchases']:,}")
            print(f"Matches: {generated['matches']:,}")
            print(f"SQLite database: {_display_path(result['database'], project_root)}")
            print(f"Markdown report: {_display_path(result['summary'], project_root)}")
            print(f"HTML dashboard: {_display_path(result['dashboard'], project_root)}")
        return 0

    parser.print_help()
    return 1


def _display_path(path_value: str, project_root: Path) -> str:
    path = Path(path_value)
    try:
        return str(path.resolve().relative_to(project_root.resolve()))
    except ValueError:
        return str(path)
