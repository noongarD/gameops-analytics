from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from gameops_analytics.pipeline import run_pipeline  # noqa: E402
from gameops_analytics.reports import parse_named_queries  # noqa: E402


class PipelineTest(unittest.TestCase):
    def test_pipeline_creates_database_and_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = run_pipeline(
                temp_dir,
                players=60,
                days=35,
                seed=123,
                end_date="2026-06-26",
                sql_dir=PROJECT_ROOT / "sql",
            )

            database_path = Path(result["database"])
            summary_path = Path(result["summary"])
            dashboard_path = Path(result["dashboard"])

            self.assertTrue(database_path.exists())
            self.assertTrue(summary_path.exists())
            self.assertTrue(dashboard_path.exists())
            self.assertIn("GameOps Analytics Report", summary_path.read_text(encoding="utf-8"))
            self.assertIn("Neon Arena GameOps Dashboard", dashboard_path.read_text(encoding="utf-8"))

            connection = sqlite3.connect(database_path)
            try:
                players = connection.execute("SELECT COUNT(*) FROM players").fetchone()[0]
                daily_rows = connection.execute("SELECT COUNT(*) FROM v_daily_kpis").fetchone()[0]
                matches = connection.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
            finally:
                connection.close()

            self.assertEqual(players, 60)
            self.assertGreater(daily_rows, 0)
            self.assertGreater(matches, 0)

    def test_all_named_queries_are_parseable(self) -> None:
        queries = parse_named_queries(PROJECT_ROOT / "sql" / "analytics_queries.sql")
        self.assertIn("latest_daily_kpis", queries)
        self.assertIn("mode_balance", queries)
        self.assertGreaterEqual(len(queries), 6)


if __name__ == "__main__":
    unittest.main()
