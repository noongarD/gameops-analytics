from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import build_paths, ensure_runtime_dirs
from .generator import generate_sources
from .load import load_sources
from .reports import export_reports


def run_pipeline(
    project_root: str | Path = ".",
    *,
    players: int = 800,
    days: int = 90,
    seed: int = 42,
    end_date: str | None = None,
    sql_dir: str | Path | None = None,
) -> dict[str, Any]:
    paths = build_paths(project_root, sql_dir=sql_dir)
    ensure_runtime_dirs(paths)

    generation_counts = generate_sources(
        paths.raw_dir,
        players=players,
        days=days,
        seed=seed,
        end_date=end_date,
    )
    load_counts = load_sources(paths.database_path, paths.raw_dir, paths.schema_path)
    report_paths = export_reports(paths.database_path, paths.analytics_queries_path, paths.reports_dir)

    return {
        "project_root": str(paths.root),
        "database": str(paths.database_path),
        "summary": str(report_paths["summary"]),
        "dashboard": str(report_paths["dashboard"]),
        "tables_dir": str(report_paths["tables_dir"]),
        "generated": generation_counts,
        "loaded": load_counts,
    }
