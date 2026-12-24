import os
import tempfile
import unittest

from phishguard.database import (
    get_daily_scan_activity,
    get_dashboard_metrics,
    get_detection_indicators,
    get_quiz_attempts,
    get_quiz_metrics,
    get_recent_scans,
    get_risk_comparison,
    get_scan_history,
    init_db,
    save_quiz_attempt,
    save_scan,
)
from phishguard.detection import analyze_url


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "history.sqlite3")
        init_db(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_persists_scan_and_returns_newest_first(self):
        first = save_scan(self.database_path, analyze_url("https://first.example"))
        second = save_scan(self.database_path, analyze_url("https://second.example"))

        recent = get_recent_scans(self.database_path)

        self.assertEqual([scan["id"] for scan in recent], [second["id"], first["id"]])
        self.assertEqual(recent[0]["hostname"], "second.example")
        self.assertEqual(recent[0]["reasons"], second["reasons"])

    def test_dashboard_analytics_are_based_on_saved_scans(self):
        save_scan(self.database_path, analyze_url("https://first.example"))
        save_scan(
            self.database_path,
            analyze_url("http://192.0.2.10/login?verify=1"),
        )

        dashboard = get_dashboard_metrics(self.database_path)
        comparison = get_risk_comparison(self.database_path)
        indicators = get_detection_indicators(self.database_path)
        activity = get_daily_scan_activity(self.database_path, days=7)

        self.assertEqual(dashboard["total_scans"], 2)
        self.assertEqual(dashboard["risk_counts"]["safe"], 1)
        self.assertEqual(dashboard["risk_counts"]["high-risk"], 1)
        self.assertEqual(sum(item["count"] for item in activity), 2)
        self.assertEqual(
            next(item for item in comparison if item["risk_level"] == "high-risk")[
                "count"
            ],
            1,
        )
        self.assertTrue(any("raw IP address" in item["indicator"] for item in indicators))

    def test_history_paginates_and_filters_with_validated_parameters(self):
        save_scan(self.database_path, analyze_url("https://first.example"))
        save_scan(
            self.database_path,
            analyze_url("http://192.0.2.10/login?verify=1"),
        )

        first_page = get_scan_history(self.database_path, page=1, per_page=1)
        risky_scans = get_scan_history(
            self.database_path, risk_level="high-risk"
        )

        self.assertEqual(first_page["total"], 2)
        self.assertEqual(first_page["pages"], 2)
        self.assertEqual(len(first_page["scans"]), 1)
        self.assertEqual(risky_scans["total"], 1)
        self.assertEqual(risky_scans["scans"][0]["risk_level"], "high-risk")
        with self.assertRaises(ValueError):
            get_scan_history(self.database_path, risk_level="not-a-risk")

    def test_quiz_attempts_are_saved_and_metrics_are_derived(self):
        attempt = save_quiz_attempt(self.database_path, 4, 5)
        metrics = get_quiz_metrics(self.database_path)

        self.assertEqual(attempt["score"], 80)
        self.assertEqual(metrics, {"attempts": 1, "average_score": 80.0})
        self.assertEqual(get_quiz_attempts(self.database_path)[0]["id"], attempt["id"])
        with self.assertRaises(ValueError):
            save_quiz_attempt(self.database_path, 6, 5)

    def test_schema_initialization_is_idempotent_and_preserves_scans(self):
        saved = save_scan(self.database_path, analyze_url("https://kept.example"))

        init_db(self.database_path)

        self.assertEqual(get_recent_scans(self.database_path)[0]["id"], saved["id"])


if __name__ == "__main__":
    unittest.main()
