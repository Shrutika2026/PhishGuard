"""SQLite persistence for URL scan history."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import date, datetime, timedelta, timezone

_RISK_LEVELS = ("safe", "suspicious", "high-risk")


def _connect(database_path: str) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(database_path: str) -> None:
    connection = _connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                hostname TEXT NOT NULL,
                score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
                risk_level TEXT NOT NULL
                    CHECK (risk_level IN ('safe', 'suspicious', 'high-risk')),
                reasons TEXT NOT NULL,
                scanned_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                correct_answers INTEGER NOT NULL
                    CHECK (correct_answers >= 0),
                total_questions INTEGER NOT NULL
                    CHECK (total_questions > 0),
                score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
                completed_at TEXT NOT NULL,
                CHECK (correct_answers <= total_questions)
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_scans_scanned_at ON scans(scanned_at)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_scans_risk_level ON scans(risk_level)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_quiz_attempts_completed_at "
            "ON quiz_attempts(completed_at)"
        )
        connection.commit()
    finally:
        connection.close()


def save_scan(database_path: str, result: dict[str, object]) -> dict[str, object]:
    scanned_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    connection = _connect(database_path)
    try:
        cursor = connection.execute(
            """
            INSERT INTO scans (url, hostname, score, risk_level, reasons, scanned_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                result["url"],
                result["hostname"],
                result["score"],
                result["risk_level"],
                json.dumps(result["reasons"]),
                scanned_at,
            ),
        )
        connection.commit()
        return {**result, "id": cursor.lastrowid, "scanned_at": scanned_at}
    finally:
        connection.close()


def get_recent_scans(database_path: str, limit: int = 10) -> list[dict[str, object]]:
    connection = _connect(database_path)
    try:
        rows = connection.execute(
            "SELECT id, url, hostname, score, risk_level, reasons, scanned_at "
            "FROM scans ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "id": row["id"],
                "url": row["url"],
                "hostname": row["hostname"],
                "score": row["score"],
                "risk_level": row["risk_level"],
                "reasons": json.loads(row["reasons"]),
                "scanned_at": row["scanned_at"],
            }
            for row in rows
        ]
    finally:
        connection.close()


def get_dashboard_metrics(database_path: str) -> dict[str, object]:
    connection = _connect(database_path)
    try:
        summary = connection.execute(
            "SELECT COUNT(*) AS total_scans, AVG(score) AS average_score, "
            "MAX(scanned_at) AS latest_scan FROM scans"
        ).fetchone()
        risk_rows = connection.execute(
            "SELECT risk_level, COUNT(*) AS scan_count FROM scans "
            "GROUP BY risk_level"
        ).fetchall()
        risk_counts = {level: 0 for level in _RISK_LEVELS}
        for row in risk_rows:
            risk_counts[row["risk_level"]] = row["scan_count"]

        return {
            "total_scans": summary["total_scans"],
            "average_score": (
                round(summary["average_score"], 1)
                if summary["average_score"] is not None
                else None
            ),
            "latest_scan": summary["latest_scan"],
            "risk_counts": risk_counts,
        }
    finally:
        connection.close()


def get_daily_scan_activity(
    database_path: str, days: int = 14
) -> list[dict[str, object]]:
    if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= 365:
        raise ValueError("Days must be an integer between 1 and 365.")

    today = datetime.now(timezone.utc).date()
    start_day = today - timedelta(days=days - 1)
    connection = _connect(database_path)
    try:
        rows = connection.execute(
            "SELECT date(scanned_at) AS scan_day, COUNT(*) AS scan_count "
            "FROM scans WHERE date(scanned_at) >= ? AND date(scanned_at) <= ? "
            "GROUP BY date(scanned_at) ORDER BY scan_day",
            (start_day.isoformat(), today.isoformat()),
        ).fetchall()
        counts = {row["scan_day"]: row["scan_count"] for row in rows}
        return [
            {
                "date": (start_day + timedelta(days=offset)).isoformat(),
                "count": counts.get(
                    (start_day + timedelta(days=offset)).isoformat(), 0
                ),
            }
            for offset in range(days)
        ]
    finally:
        connection.close()


def get_risk_comparison(database_path: str) -> list[dict[str, object]]:
    connection = _connect(database_path)
    try:
        rows = connection.execute(
            "SELECT risk_level, COUNT(*) AS scan_count, AVG(score) AS average_score "
            "FROM scans GROUP BY risk_level"
        ).fetchall()
        metrics = {row["risk_level"]: row for row in rows}
        return [
            {
                "risk_level": level,
                "count": metrics[level]["scan_count"] if level in metrics else 0,
                "average_score": (
                    round(metrics[level]["average_score"], 1)
                    if level in metrics
                    else None
                ),
            }
            for level in _RISK_LEVELS
        ]
    finally:
        connection.close()


def get_detection_indicators(database_path: str) -> list[dict[str, object]]:
    connection = _connect(database_path)
    try:
        rows = connection.execute("SELECT reasons FROM scans").fetchall()
        counts: Counter[str] = Counter()
        for row in rows:
            counts.update(json.loads(row["reasons"]))
        return [
            {"indicator": indicator, "count": count}
            for indicator, count in counts.most_common()
        ]
    finally:
        connection.close()


def get_scan_history(
    database_path: str,
    page: int = 1,
    per_page: int = 20,
    risk_level: str | None = None,
) -> dict[str, object]:
    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        raise ValueError("Page must be a positive integer.")
    if (
        not isinstance(per_page, int)
        or isinstance(per_page, bool)
        or not 1 <= per_page <= 100
    ):
        raise ValueError("Page size must be an integer between 1 and 100.")
    if risk_level is not None and risk_level not in _RISK_LEVELS:
        raise ValueError("Unknown risk level.")

    where_clause = " WHERE risk_level = ?" if risk_level else ""
    parameters: tuple[object, ...] = (risk_level,) if risk_level else ()
    offset = (page - 1) * per_page
    connection = _connect(database_path)
    try:
        total = connection.execute(
            "SELECT COUNT(*) FROM scans" + where_clause, parameters
        ).fetchone()[0]
        rows = connection.execute(
            "SELECT id, url, hostname, score, risk_level, reasons, scanned_at "
            "FROM scans"
            + where_clause
            + " ORDER BY id DESC LIMIT ? OFFSET ?",
            parameters + (per_page, offset),
        ).fetchall()
        scans = [
            {
                "id": row["id"],
                "url": row["url"],
                "hostname": row["hostname"],
                "score": row["score"],
                "risk_level": row["risk_level"],
                "reasons": json.loads(row["reasons"]),
                "scanned_at": row["scanned_at"],
            }
            for row in rows
        ]
        return {
            "scans": scans,
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": (total + per_page - 1) // per_page,
            "risk_level": risk_level,
        }
    finally:
        connection.close()


def iter_scan_records(database_path: str, batch_size: int = 500):
    if (
        not isinstance(batch_size, int)
        or isinstance(batch_size, bool)
        or not 1 <= batch_size <= 5000
    ):
        raise ValueError("Batch size must be an integer between 1 and 5000.")

    connection = _connect(database_path)
    try:
        cursor = connection.execute(
            "SELECT id, url, hostname, score, risk_level, reasons, scanned_at "
            "FROM scans ORDER BY id DESC"
        )
        while rows := cursor.fetchmany(batch_size):
            for row in rows:
                record = dict(row)
                record["reasons"] = json.loads(record["reasons"])
                yield record
    finally:
        connection.close()


def save_quiz_attempt(
    database_path: str, correct_answers: int, total_questions: int
) -> dict[str, object]:
    if (
        not isinstance(correct_answers, int)
        or isinstance(correct_answers, bool)
        or not isinstance(total_questions, int)
        or isinstance(total_questions, bool)
        or total_questions < 1
        or correct_answers < 0
        or correct_answers > total_questions
    ):
        raise ValueError("Quiz scores must contain valid question counts.")

    score = round(correct_answers / total_questions * 100)
    completed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    connection = _connect(database_path)
    try:
        cursor = connection.execute(
            "INSERT INTO quiz_attempts "
            "(correct_answers, total_questions, score, completed_at) "
            "VALUES (?, ?, ?, ?)",
            (correct_answers, total_questions, score, completed_at),
        )
        connection.commit()
        return {
            "id": cursor.lastrowid,
            "correct_answers": correct_answers,
            "total_questions": total_questions,
            "score": score,
            "completed_at": completed_at,
        }
    finally:
        connection.close()


def get_quiz_attempts(
    database_path: str, limit: int = 10
) -> list[dict[str, object]]:
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Attempt limit must be an integer between 1 and 100.")

    connection = _connect(database_path)
    try:
        rows = connection.execute(
            "SELECT id, correct_answers, total_questions, score, completed_at "
            "FROM quiz_attempts ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_quiz_metrics(database_path: str) -> dict[str, object]:
    connection = _connect(database_path)
    try:
        row = connection.execute(
            "SELECT COUNT(*) AS attempts, AVG(score) AS average_score "
            "FROM quiz_attempts"
        ).fetchone()
        return {
            "attempts": row["attempts"],
            "average_score": (
                round(row["average_score"], 1)
                if row["average_score"] is not None
                else None
            ),
        }
    finally:
        connection.close()
