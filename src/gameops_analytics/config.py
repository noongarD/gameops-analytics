from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    root: Path
    data_dir: Path
    raw_dir: Path
    database_path: Path
    reports_dir: Path
    tables_dir: Path
    sql_dir: Path
    schema_path: Path
    analytics_queries_path: Path


def build_paths(project_root: str | Path, sql_dir: str | Path | None = None) -> ProjectPaths:
    root = Path(project_root).resolve()
    resolved_sql_dir = Path(sql_dir).resolve() if sql_dir else root / "sql"
    data_dir = root / "data"
    reports_dir = root / "reports"
    return ProjectPaths(
        root=root,
        data_dir=data_dir,
        raw_dir=data_dir / "raw",
        database_path=data_dir / "gameops.sqlite",
        reports_dir=reports_dir,
        tables_dir=reports_dir / "tables",
        sql_dir=resolved_sql_dir,
        schema_path=resolved_sql_dir / "schema.sql",
        analytics_queries_path=resolved_sql_dir / "analytics_queries.sql",
    )


def ensure_runtime_dirs(paths: ProjectPaths) -> None:
    paths.raw_dir.mkdir(parents=True, exist_ok=True)
    paths.tables_dir.mkdir(parents=True, exist_ok=True)
