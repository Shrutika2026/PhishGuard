import json
import os
import re
import tempfile
import unittest

from app import create_app
from phishguard.database import get_quiz_metrics, save_quiz_attempt, save_scan
from phishguard.detection import analyze_url
from phishguard.quiz import QUIZ_QUESTIONS


class FlaskApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.client = create_app(
            {"TESTING": True, "DATABASE": self.database_path}
        ).test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_health_endpoint(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_dashboard_scanner_and_history_pages_load(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Threat", response.data)
        self.assertIn(b"/scanner", response.data)
        self.assertIn(b"/static/js/app.js", response.data)
        self.assertIn(b"/static/css/styles.css", response.data)
        self.assertEqual(self.client.get("/scanner").status_code, 200)
        self.assertEqual(self.client.get("/history").status_code, 200)
        for asset_path in (
            "/static/js/app.js",
            "/static/js/charts.js",
            "/static/js/vendor/chart.umd.js",
            "/static/css/styles.css",
        ):
            asset_response = self.client.get(asset_path)
            try:
                self.assertEqual(asset_response.status_code, 200)
            finally:
                asset_response.close()
        self.assertEqual(self.client.get("/analytics").status_code, 200)
        self.assertEqual(self.client.get("/reports").status_code, 200)
        self.assertEqual(self.client.get("/awareness").status_code, 200)
        self.assertEqual(self.client.get("/quiz").status_code, 200)
        self.assertEqual(self.client.get("/about").status_code, 200)

    def test_quiz_is_scored_server_side_and_saved(self):
        response = self.client.get("/quiz")
        self.assertNotIn(b"answer_index", response.data)
        with self.client.session_transaction() as state:
            question_ids = state["quiz_question_ids"]
        questions_by_id = {question["id"]: question for question in QUIZ_QUESTIONS}
        answers = {
            question_id: str(questions_by_id[question_id]["answer_index"])
            for question_id in question_ids
        }

        result = self.client.post("/quiz", data=answers)

        self.assertEqual(result.status_code, 200)
        self.assertIn(b"100%", result.data)
        self.assertEqual(get_quiz_metrics(self.database_path)["attempts"], 1)

    def test_quiz_uses_new_questions_until_the_bank_cycles(self):
        questions_by_id = {question["id"]: question for question in QUIZ_QUESTIONS}
        seen_question_ids = set()

        for _ in range(3):
            self.assertEqual(self.client.get("/quiz").status_code, 200)
            with self.client.session_transaction() as state:
                question_ids = state["quiz_question_ids"]
            self.assertEqual(len(question_ids), 6)
            self.assertEqual(len(set(question_ids)), 6)
            self.assertFalse(seen_question_ids.intersection(question_ids))

            answers = {
                question_id: str(questions_by_id[question_id]["answer_index"])
                for question_id in question_ids
            }
            self.assertEqual(self.client.post("/quiz", data=answers).status_code, 200)
            seen_question_ids.update(question_ids)

        self.assertEqual(len(seen_question_ids), len(QUIZ_QUESTIONS))
        self.assertEqual(self.client.get("/quiz").status_code, 200)
        with self.client.session_transaction() as state:
            next_question_ids = state["quiz_question_ids"]
        self.assertEqual(len(next_question_ids), 6)
        self.assertNotEqual(set(next_question_ids), set(question_ids))

    def test_quiz_rejects_missing_answers_without_saving_attempt(self):
        self.client.get("/quiz")
        response = self.client.post("/quiz", data={"q1": "0"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(get_quiz_metrics(self.database_path)["attempts"], 0)

    def test_csv_report_contains_saved_scan_data(self):
        self.client.post("/api/scan", json={"url": "https://example.com"})

        response = self.client.get("/reports/scans.csv")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn(b"scan_id,url,hostname", response.data)
        self.assertIn(b"example.com", response.data)

    def test_analytics_embeds_zero_risk_and_fifty_percent_quiz_data(self):
        save_scan(self.database_path, analyze_url("https://example.com"))
        save_quiz_attempt(self.database_path, correct_answers=3, total_questions=6)

        response = self.client.get("/analytics")

        match = re.search(
            rb'<script id="analytics-chart-data" type="application/json">(.*?)</script>',
            response.data,
            re.DOTALL,
        )
        self.assertIsNotNone(match)
        chart_data = json.loads(match.group(1))
        self.assertEqual(chart_data["riskComparison"]["values"], [0.0, None, None])
        self.assertEqual(chart_data["riskComparison"]["counts"], [1, 0, 0])
        self.assertEqual(chart_data["quizPerformance"]["values"], [50])
        self.assertEqual(len(chart_data["quizPerformance"]["labels"]), 1)

    def test_scan_endpoint_returns_detection_result(self):
        response = self.client.post("/api/scan", json={"url": "https://example.com"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["risk_level"], "safe")

    def test_scan_is_saved_and_returned_by_history_endpoint(self):
        self.client.post("/api/scan", json={"url": "https://example.com"})

        restarted_client = create_app(
            {"TESTING": True, "DATABASE": self.database_path}
        ).test_client()
        response = restarted_client.get("/api/history")
        scans = response.get_json()["scans"]

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(scans), 1)
        self.assertEqual(scans[0]["hostname"], "example.com")

    def test_scan_endpoint_reports_invalid_payloads(self):
        for payload in ({}, {"url": "javascript:alert(1)"}, {"url": None}):
            with self.subTest(payload=payload):
                response = self.client.post("/api/scan", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
