"""Server-rendered PhishGuard pages."""

from __future__ import annotations

import csv
import io

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    render_template,
    request,
    session,
)

from phishguard.database import (
    get_dashboard_metrics,
    get_daily_scan_activity,
    get_detection_indicators,
    get_quiz_attempts,
    get_quiz_metrics,
    get_recent_scans,
    get_risk_comparison,
    get_scan_history,
    iter_scan_records,
    save_quiz_attempt,
)
from phishguard.quiz import get_next_question_ids, get_public_questions, grade_quiz

pages = Blueprint("pages", __name__)


@pages.get("/")
def dashboard():
    database_path = current_app.config["DATABASE"]
    metrics = get_dashboard_metrics(database_path)
    daily_activity = get_daily_scan_activity(database_path, days=14)
    return render_template(
        "index.html",
        active_page="dashboard",
        metrics=metrics,
        recent_scans=get_recent_scans(database_path, limit=5),
        dashboard_charts={
            "riskDistribution": {
                "labels": ["Safe", "Suspicious", "High risk"],
                "values": [
                    metrics["risk_counts"]["safe"],
                    metrics["risk_counts"]["suspicious"],
                    metrics["risk_counts"]["high-risk"],
                ],
            },
            "dailyActivity": {
                "labels": [item["date"] for item in daily_activity],
                "values": [item["count"] for item in daily_activity],
            },
            "averageScore": metrics["average_score"],
        },
    )


@pages.get("/scanner")
def scanner():
    return render_template("scanner.html", active_page="scanner")


@pages.get("/history")
def history():
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400, description="Page must be a positive integer.")

    risk_level = request.args.get("risk") or None
    try:
        result = get_scan_history(
            current_app.config["DATABASE"],
            page=page,
            per_page=15,
            risk_level=risk_level,
        )
    except ValueError as error:
        abort(400, description=str(error))

    return render_template(
        "history.html",
        active_page="history",
        history=result,
    )


@pages.get("/analytics")
def analytics():
    database_path = current_app.config["DATABASE"]
    comparison = get_risk_comparison(database_path)
    indicators = get_detection_indicators(database_path)
    quiz_attempts = list(reversed(get_quiz_attempts(database_path, limit=20)))
    quiz_metrics = get_quiz_metrics(database_path)
    return render_template(
        "analytics.html",
        active_page="analytics",
        quiz_metrics=quiz_metrics,
        chart_data={
            "riskComparison": {
                "labels": [item["risk_level"].replace("-", " ").title() for item in comparison],
                "values": [item["average_score"] for item in comparison],
                "counts": [item["count"] for item in comparison],
            },
            "indicators": {
                "labels": [item["indicator"] for item in indicators[:8]],
                "values": [item["count"] for item in indicators[:8]],
            },
            "quizPerformance": {
                "labels": [item["completed_at"] for item in quiz_attempts],
                "values": [item["score"] for item in quiz_attempts],
            },
        },
    )


@pages.get("/reports")
def reports():
    database_path = current_app.config["DATABASE"]
    return render_template(
        "reports.html",
        active_page="reports",
        metrics=get_dashboard_metrics(database_path),
        risk_comparison=get_risk_comparison(database_path),
        quiz_metrics=get_quiz_metrics(database_path),
    )


def _csv_line(values: list[object]) -> str:
    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerow(values)
    return buffer.getvalue()


def _spreadsheet_safe(value: object) -> str:
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


@pages.get("/reports/scans.csv")
def export_scan_report():
    database_path = current_app.config["DATABASE"]

    def generate_rows():
        yield _csv_line(
            ["scan_id", "url", "hostname", "risk_level", "score", "reasons", "scanned_at"]
        )
        for scan in iter_scan_records(database_path):
            yield _csv_line(
                [
                    scan["id"],
                    _spreadsheet_safe(scan["url"]),
                    _spreadsheet_safe(scan["hostname"]),
                    scan["risk_level"],
                    scan["score"],
                    _spreadsheet_safe("; ".join(scan["reasons"])),
                    scan["scanned_at"],
                ]
            )

    return Response(
        generate_rows(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="phishguard-scans.csv"',
            "Cache-Control": "no-store",
        },
    )


def _quiz_session_ids(key: str) -> list[str]:
    value = session.get(key, [])
    if not isinstance(value, list):
        return []
    return [question_id for question_id in value if isinstance(question_id, str)]


def _start_quiz() -> list[str]:
    question_ids = get_next_question_ids(
        _quiz_session_ids("quiz_used_question_ids"),
        _quiz_session_ids("quiz_last_question_ids"),
    )
    session["quiz_question_ids"] = question_ids
    return question_ids


def _active_quiz_ids() -> list[str] | None:
    question_ids = session.get("quiz_question_ids")
    if not isinstance(question_ids, list):
        return None
    try:
        get_public_questions(question_ids)
    except ValueError:
        session.pop("quiz_question_ids", None)
        return None
    return question_ids


@pages.get("/awareness")
def awareness():
    return render_template("awareness.html", active_page="awareness")


@pages.route("/quiz", methods=["GET", "POST"])
def quiz():
    if request.method == "GET":
        question_ids = _active_quiz_ids()
        if question_ids is None:
            question_ids = _start_quiz()
        return render_template(
            "quiz.html",
            active_page="quiz",
            questions=get_public_questions(question_ids),
            quiz_result=None,
            error=None,
        )

    question_ids = _active_quiz_ids()
    if question_ids is None:
        question_ids = _start_quiz()
        return (
            render_template(
                "quiz.html",
                active_page="quiz",
                questions=get_public_questions(question_ids),
                quiz_result=None,
                error="This quiz attempt expired. Please answer the questions below.",
            ),
            400,
        )

    questions = get_public_questions(question_ids)
    try:
        result = grade_quiz(request.form.to_dict(), question_ids)
    except ValueError as error:
        return (
            render_template(
                "quiz.html",
                active_page="quiz",
                questions=questions,
                quiz_result=None,
                error=str(error),
            ),
            400,
        )

    used_ids = _quiz_session_ids("quiz_used_question_ids")
    session["quiz_used_question_ids"] = list(dict.fromkeys([*used_ids, *question_ids]))
    session["quiz_last_question_ids"] = question_ids
    session.pop("quiz_question_ids", None)

    attempt = save_quiz_attempt(
        current_app.config["DATABASE"],
        result["correct_answers"],
        result["total_questions"],
    )
    return render_template(
        "quiz.html",
        active_page="quiz",
        questions=questions,
        quiz_result=result,
        attempt=attempt,
        error=None,
    )


@pages.get("/about")
def about():
    return render_template("about.html", active_page="about")
