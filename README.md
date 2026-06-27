# GameOps Analytics Pipeline

Automated Python and SQLite analytics project for a fictional live-service game, **Neon Arena**. The pipeline generates reproducible gameplay telemetry, loads it into a local SQLite warehouse, runs SQL analytics views, and exports GitHub-ready reports.

This is designed as a portfolio project: it shows Python automation, SQL modeling, data quality checks, scheduled GitHub Actions, and analytics storytelling in one small repository.

## What it demonstrates

- Python ETL pipeline with a CLI entry point.
- SQLite schema, indexes, analytical views, and named reporting queries.
- Synthetic game telemetry for players, sessions, purchases, and matches.
- Automated Markdown and CSV report generation.
- Unit tests for the pipeline and SQL query parser.
- GitHub Actions workflow that runs tests and rebuilds reports on a schedule.

## Architecture

```mermaid
flowchart LR
    A["Synthetic telemetry generator"] --> B["CSV raw zone"]
    B --> C["SQLite warehouse"]
    C --> D["SQL views"]
    D --> E["Named SQL report queries"]
    E --> F["Markdown summary"]
    E --> G["CSV exports"]
    H["GitHub Actions schedule"] --> A
```

## Screenshots

![Dashboard overview](docs/screenshots/dashboard-overview.png)

![Pipeline run](docs/screenshots/pipeline-run.png)

## Project structure

```text
.
|-- automation/                 # Local automation scripts
|-- data/                       # Generated raw files and SQLite database
|-- reports/                    # Generated Markdown and CSV reports
|-- sql/
|   |-- schema.sql              # Tables, indexes, and analytics views
|   `-- analytics_queries.sql   # Named queries used by the report exporter
|-- src/gameops_analytics/      # Python package
|-- tests/                      # Unit tests
`-- .github/workflows/          # Scheduled GitHub automation
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m gameops_analytics run --players 800 --days 90 --seed 42
```

On Windows PowerShell:

```powershell
.\automation\run_pipeline.ps1
```

The run creates:

- `data/raw/*.csv`
- `data/gameops.sqlite`
- `reports/summary.md`
- `reports/dashboard.html`
- `reports/tables/*.csv`

## Example analyses

The SQL layer answers questions that are common in game analytics:

- What are daily active users, ARPDAU, payer conversion, and playtime?
- Which acquisition channels produce the highest LTV?
- Which player archetypes monetize best?
- How does D1, D7, D14, and D30 retention change by signup cohort?
- Which game modes or character classes look unbalanced by win rate?
- Which SKUs drive the most revenue?

## Run tests

```bash
python -m unittest discover -s tests
```

## Automation

The workflow in `.github/workflows/nightly-report.yml` runs on demand and every day at 06:17 UTC. It installs the package, runs tests, rebuilds the SQLite database, exports reports, and uploads them as a workflow artifact.

## Portfolio talking points

- The generator creates deterministic data, so reports are reproducible and testable.
- SQL views separate warehouse modeling from report queries.
- The report exporter parses named SQL blocks, which keeps business logic inspectable by analysts.
- GitHub Actions turns the project into an automated reporting job rather than a one-off script.

## Next improvements

- Add a Streamlit or Plotly dashboard on top of the generated SQLite database.
- Add dbt models if you want a more analytics-engineering-oriented version.
- Replace the synthetic generator with real telemetry from an API or event stream.
