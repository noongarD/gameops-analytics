from __future__ import annotations

import csv
import html
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class QueryResult:
    name: str
    columns: list[str]
    rows: list[sqlite3.Row]
    csv_path: Path


def export_reports(database_path: str | Path, query_path: str | Path, output_dir: str | Path) -> dict[str, Path]:
    database = Path(database_path)
    queries_file = Path(query_path)
    reports_dir = Path(output_dir)
    tables_dir = reports_dir / "tables"
    reports_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    named_queries = parse_named_queries(queries_file)
    results: list[QueryResult] = []

    connection = sqlite3.connect(database)
    try:
        connection.row_factory = sqlite3.Row
        for name, sql in named_queries.items():
            cursor = connection.execute(sql)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            csv_path = tables_dir / f"{name}.csv"
            _write_result_csv(csv_path, columns, rows)
            results.append(QueryResult(name=name, columns=columns, rows=rows, csv_path=csv_path))
    finally:
        connection.close()

    summary_path = reports_dir / "summary.md"
    summary_path.write_text(_build_summary_markdown(results), encoding="utf-8")
    dashboard_path = reports_dir / "dashboard.html"
    dashboard_path.write_text(_build_dashboard_html(results), encoding="utf-8")
    return {"summary": summary_path, "dashboard": dashboard_path, "tables_dir": tables_dir}


def parse_named_queries(query_path: str | Path) -> dict[str, str]:
    path = Path(query_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing analytics query file: {path}")

    queries: dict[str, str] = {}
    current_name: str | None = None
    current_lines: list[str] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("-- name:"):
            if current_name:
                queries[current_name] = _clean_sql(current_lines)
            current_name = stripped.split(":", 1)[1].strip()
            current_lines = []
            continue
        if current_name:
            current_lines.append(line)

    if current_name:
        queries[current_name] = _clean_sql(current_lines)

    if not queries:
        raise ValueError(f"No named queries found in {path}")
    return queries


def _clean_sql(lines: Iterable[str]) -> str:
    sql = "\n".join(lines).strip()
    if sql.endswith(";"):
        sql = sql[:-1]
    return sql


def _write_result_csv(path: Path, columns: list[str], rows: list[sqlite3.Row]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[column] for column in columns])


def _build_summary_markdown(results: list[QueryResult]) -> str:
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lookup = {result.name: result for result in results}
    headline = _headline_metrics(lookup.get("latest_daily_kpis"))

    sections = [
        "# GameOps Analytics Report",
        "",
        f"Generated automatically at `{generated_at}`.",
        "",
        "## Headline metrics",
        "",
        _markdown_table(["metric", "value"], headline),
        "",
        "## SQL outputs",
        "",
    ]

    for result in results:
        title = result.name.replace("_", " ").title()
        sections.extend(
            [
                f"### {title}",
                "",
                f"Exported CSV: `reports/tables/{result.csv_path.name}`",
                "",
                _markdown_table(result.columns, result.rows[:12]),
                "",
            ]
        )

    return "\n".join(sections)


def _build_dashboard_html(results: list[QueryResult]) -> str:
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lookup = {result.name: result for result in results}
    latest_daily = lookup.get("latest_daily_kpis")
    acquisition = lookup.get("acquisition_performance")
    mode_balance = lookup.get("mode_balance")
    archetypes = lookup.get("archetype_monetization")
    health = lookup.get("automation_health")

    latest = latest_daily.rows[0] if latest_daily and latest_daily.rows else {}
    daily_rows = list(reversed(latest_daily.rows)) if latest_daily else []
    acquisition_rows = acquisition.rows if acquisition else []
    mode_rows = mode_balance.rows[:8] if mode_balance else []
    archetype_rows = archetypes.rows if archetypes else []

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GameOps Analytics Dashboard</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #16212b;
      --muted: #607080;
      --line: #d9e1e8;
      --panel: #ffffff;
      --bg: #f5f7fa;
      --teal: #007a78;
      --amber: #b66a00;
      --coral: #c74e42;
      --violet: #6251b5;
      --green: #297c4d;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, Segoe UI, Arial, sans-serif;
      letter-spacing: 0;
    }}
    header {{
      background: #101820;
      color: white;
      padding: 26px 36px 30px;
      border-bottom: 5px solid var(--teal);
    }}
    h1, h2, h3, p {{ margin: 0; }}
    h1 {{ font-size: 34px; line-height: 1.08; font-weight: 760; }}
    h2 {{ font-size: 20px; margin-bottom: 16px; }}
    h3 {{ font-size: 14px; color: var(--muted); text-transform: uppercase; margin-bottom: 6px; }}
    .subhead {{ margin-top: 8px; color: #c8d3dc; font-size: 15px; }}
    main {{ max-width: 1220px; margin: 0 auto; padding: 24px; }}
    .grid {{ display: grid; gap: 16px; }}
    .metrics {{ grid-template-columns: repeat(5, minmax(150px, 1fr)); margin-bottom: 20px; }}
    .two-col {{ grid-template-columns: minmax(0, 1.35fr) minmax(320px, .65fr); }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
      box-shadow: 0 1px 2px rgba(17, 30, 43, .06);
    }}
    .metric-value {{ font-size: 28px; font-weight: 760; line-height: 1.15; }}
    .metric-detail {{ color: var(--muted); font-size: 13px; margin-top: 6px; }}
    .flow {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-top: 4px; }}
    .step {{
      border: 1px solid var(--line);
      border-left: 4px solid var(--teal);
      border-radius: 6px;
      padding: 12px;
      min-height: 76px;
      background: #fbfcfd;
    }}
    .step strong {{ display: block; font-size: 14px; margin-bottom: 5px; }}
    .step span {{ color: var(--muted); font-size: 12px; line-height: 1.35; }}
    .chart {{ width: 100%; height: 260px; display: block; }}
    .legend {{ display: flex; gap: 18px; margin-top: 10px; color: var(--muted); font-size: 13px; }}
    .legend i {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ border-bottom: 1px solid var(--line); padding: 9px 8px; text-align: left; white-space: nowrap; }}
    th {{ color: var(--muted); font-weight: 680; background: #f8fafc; }}
    .bar-row {{ display: grid; grid-template-columns: 110px 1fr 88px; gap: 10px; align-items: center; margin: 11px 0; font-size: 13px; }}
    .bar-track {{ height: 12px; background: #e8edf2; border-radius: 6px; overflow: hidden; }}
    .bar-fill {{ height: 100%; background: var(--amber); border-radius: 6px; }}
    .health {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-top: 14px; }}
    .health div {{ padding: 12px; border-radius: 6px; background: #f8fafc; border: 1px solid var(--line); }}
    .health strong {{ display: block; font-size: 18px; }}
    .health span {{ color: var(--muted); font-size: 12px; }}
    footer {{ color: var(--muted); font-size: 12px; padding: 0 24px 24px; max-width: 1220px; margin: 0 auto; }}
    @media (max-width: 900px) {{
      main {{ padding: 16px; }}
      header {{ padding: 22px 18px; }}
      .metrics, .two-col, .flow, .health {{ grid-template-columns: 1fr; }}
      th, td {{ white-space: normal; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Neon Arena GameOps Dashboard</h1>
    <p class="subhead">Automated Python + SQLite telemetry pipeline. Generated at {html.escape(generated_at)}.</p>
  </header>
  <main>
    <section class="grid metrics" aria-label="headline metrics">
      {_metric_card("Daily active users", latest, "dau", "")}
      {_metric_card("Revenue", latest, "revenue_usd", "$")}
      {_metric_card("ARPDAU", latest, "arpdau", "$")}
      {_metric_card("Payer conversion", latest, "payer_conversion_pct", "", "%")}
      {_metric_card("Sessions", latest, "sessions", "")}
    </section>

    <section class="card" style="margin-bottom: 16px;">
      <h2>Automation Flow</h2>
      <div class="flow">
        <div class="step"><strong>1. Generate</strong><span>Synthetic players, sessions, purchases, and matches.</span></div>
        <div class="step"><strong>2. Load</strong><span>CSV telemetry is loaded into a SQLite warehouse.</span></div>
        <div class="step"><strong>3. Model</strong><span>SQL views calculate KPIs, cohorts, LTV, and balance.</span></div>
        <div class="step"><strong>4. Export</strong><span>Markdown, CSV, and HTML dashboard artifacts are written.</span></div>
        <div class="step"><strong>5. Schedule</strong><span>GitHub Actions rebuilds the report automatically.</span></div>
      </div>
      {_health_grid(health)}
    </section>

    <section class="grid two-col" style="margin-bottom: 16px;">
      <div class="card">
        <h2>Daily KPI Trend</h2>
        {_svg_line_chart(daily_rows)}
        <div class="legend"><span><i style="background: var(--teal)"></i>DAU</span><span><i style="background: var(--coral)"></i>Revenue USD</span></div>
      </div>
      <div class="card">
        <h2>Acquisition Revenue</h2>
        {_bar_list(acquisition_rows)}
      </div>
    </section>

    <section class="grid two-col">
      <div class="card">
        <h2>Character / Mode Balance Watchlist</h2>
        {_html_table(mode_rows, ["mode", "character_class", "matches", "avg_damage", "win_rate_pct"])}
      </div>
      <div class="card">
        <h2>Archetype Monetization</h2>
        {_html_table(archetype_rows, ["archetype", "players", "avg_ltv_usd", "payer_rate_pct"])}
      </div>
    </section>
  </main>
  <footer>Source files: reports/summary.md and reports/tables/*.csv</footer>
</body>
</html>
"""


def _headline_metrics(latest_kpis: QueryResult | None) -> list[tuple[str, str]]:
    if not latest_kpis or not latest_kpis.rows:
        return [("status", "No KPI rows found")]

    latest = latest_kpis.rows[0]
    return [
        ("latest activity date", str(latest["activity_date"])),
        ("daily active users", str(latest["dau"])),
        ("revenue USD", f"${float(latest['revenue_usd']):,.2f}"),
        ("ARPDAU", f"${float(latest['arpdau']):,.2f}"),
        ("payer conversion", f"{float(latest['payer_conversion_pct']):.2f}%"),
    ]


def _metric_card(label: str, row: sqlite3.Row | dict[str, object], key: str, prefix: str, suffix: str = "") -> str:
    if isinstance(row, sqlite3.Row):
        keys = row.keys()
        value = row[key] if key in keys else 0
        date_value = row["activity_date"] if "activity_date" in keys else ""
    else:
        value = row.get(key, 0)
        date_value = row.get("activity_date", "")
    return (
        '<div class="card">'
        f"<h3>{html.escape(label)}</h3>"
        f'<div class="metric-value">{html.escape(_format_dashboard_value(value, prefix, suffix))}</div>'
        f'<div class="metric-detail">latest date {html.escape(str(date_value))}</div>'
        "</div>"
    )


def _health_grid(health: QueryResult | None) -> str:
    if not health:
        return ""
    cells = []
    for row in health.rows:
        cells.append(
            "<div>"
            f"<strong>{int(row['row_count']):,}</strong>"
            f"<span>{html.escape(str(row['table_name']))}</span>"
            "</div>"
        )
    return '<div class="health">' + "".join(cells) + "</div>"


def _bar_list(rows: list[sqlite3.Row]) -> str:
    if not rows:
        return "<p>No acquisition rows found.</p>"
    max_revenue = max(float(row["total_revenue_usd"]) for row in rows) or 1.0
    items = []
    for row in rows:
        width = max(3.0, float(row["total_revenue_usd"]) / max_revenue * 100)
        items.append(
            '<div class="bar-row">'
            f"<span>{html.escape(str(row['acquisition_channel']))}</span>"
            f'<div class="bar-track"><div class="bar-fill" style="width: {width:.1f}%"></div></div>'
            f"<strong>${float(row['total_revenue_usd']):,.0f}</strong>"
            "</div>"
        )
    return "".join(items)


def _svg_line_chart(rows: list[sqlite3.Row]) -> str:
    if len(rows) < 2:
        return '<svg class="chart" role="img" aria-label="No daily data"></svg>'

    width = 860
    height = 260
    pad_left = 46
    pad_top = 22
    pad_right = 22
    pad_bottom = 34
    chart_w = width - pad_left - pad_right
    chart_h = height - pad_top - pad_bottom

    dau_values = [float(row["dau"]) for row in rows]
    revenue_values = [float(row["revenue_usd"]) for row in rows]
    dau_max = max(dau_values) or 1.0
    revenue_max = max(revenue_values) or 1.0

    def points(values: list[float], maximum: float) -> str:
        coords = []
        for index, value in enumerate(values):
            x = pad_left + (index / (len(values) - 1)) * chart_w
            y = pad_top + chart_h - (value / maximum) * chart_h
            coords.append(f"{x:.1f},{y:.1f}")
        return " ".join(coords)

    grid_lines = []
    for step in range(5):
        y = pad_top + (step / 4) * chart_h
        grid_lines.append(f'<line x1="{pad_left}" y1="{y:.1f}" x2="{width - pad_right}" y2="{y:.1f}" stroke="#d9e1e8" />')

    first_label = html.escape(str(rows[0]["activity_date"])[5:])
    last_label = html.escape(str(rows[-1]["activity_date"])[5:])
    return f"""
        <svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="Daily active users and revenue trend">
          <rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff" />
          {''.join(grid_lines)}
          <polyline points="{points(dau_values, dau_max)}" fill="none" stroke="#007a78" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
          <polyline points="{points(revenue_values, revenue_max)}" fill="none" stroke="#c74e42" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />
          <text x="{pad_left}" y="{height - 8}" fill="#607080" font-size="12">{first_label}</text>
          <text x="{width - pad_right - 40}" y="{height - 8}" fill="#607080" font-size="12">{last_label}</text>
          <text x="8" y="{pad_top + 8}" fill="#607080" font-size="12">high</text>
          <text x="8" y="{height - pad_bottom}" fill="#607080" font-size="12">low</text>
        </svg>
    """


def _html_table(rows: list[sqlite3.Row], columns: list[str]) -> str:
    if not rows:
        return "<p>No rows returned.</p>"
    header = "".join(f"<th>{html.escape(column.replace('_', ' ').title())}</th>" for column in columns)
    body_rows = []
    for row in rows:
        cells = "".join(f"<td>{html.escape(_format_cell(row[column]))}</td>" for column in columns)
        body_rows.append(f"<tr>{cells}</tr>")
    return f"<table><thead><tr>{header}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"


def _format_dashboard_value(value: object, prefix: str = "", suffix: str = "") -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return f"{prefix}{value}{suffix}"
    if suffix == "%":
        return f"{number:.2f}%"
    if prefix == "$":
        return f"${number:,.2f}"
    return f"{number:,.0f}"


def _markdown_table(columns: list[str], rows: Iterable[sqlite3.Row | tuple[str, str]]) -> str:
    row_list = list(rows)
    if not row_list:
        return "_No rows returned._"

    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    body = []
    for row in row_list:
        if isinstance(row, tuple):
            values = row
        else:
            values = [row[column] for column in columns]
        body.append("| " + " | ".join(_format_cell(value) for value in values) + " |")
    return "\n".join([header, separator, *body])


def _format_cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value).replace("|", "\\|")
