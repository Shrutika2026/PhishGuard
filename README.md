# PhishGuard

PhishGuard is a local phishing detection and awareness system built with Flask
and SQLite. It combines an explainable URL heuristic, scan history,
database-backed charts and reports, and a short awareness quiz.

## Run on Windows (PowerShell)

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>. Stop the development server with `Ctrl+C`.

## Pages

- `/` — Dashboard with scan totals, risk distribution, daily activity, and recent scans.
- `/scanner` — Submit a URL for local heuristic analysis.
- `/history` — Browse saved scans and filter by risk level.
- `/analytics` — Compare scan risks, detector reasons, and saved quiz scores.
- `/awareness` — Practical guidance for spotting phishing attempts.
- `/quiz` — Answer six server-scored questions selected from a rotating question bank; questions do not repeat until the bank cycles, and attempts are stored locally.
- `/reports` — Review database totals and download scan rows as CSV.
- `/about` — Project scope, detection signals, and limitations.

## Detection and privacy

The detection engine uses URL patterns such as raw-IP hosts, embedded
credentials, known link shorteners, punycode, excessive subdomains, long URLs,
unencrypted HTTP, and account-sensitive terms. Its `safe`, `suspicious`, or
`high-risk` assessment is heuristic—not a guarantee, a reputation lookup, or
proof that a site is malicious.

Submitted URLs are **never fetched, resolved, or opened**. Scans and quiz
attempt summaries are stored in `instance/phishguard.sqlite3`. Charts and
reports are derived from those local records; when a dataset has no rows, the
page shows an empty state rather than invented statistics.

Chart.js 4.4.8 is served locally from `phishguard/static/js/vendor/`, so the
charts do not need a third-party runtime request. Its license is included next
to the bundled library.

## API

- `GET /api/health` — application health status.
- `POST /api/scan` — scan a URL using JSON such as `{"url":"https://example.com"}`.
- `GET /api/history` — return the ten most recent scans as JSON.
- `GET /reports/scans.csv` — download saved scan records as CSV.

## Tests

```powershell
python -m unittest discover -s tests -v
python -m compileall -q app.py phishguard tests
```

## Main project files

- `app.py` — Flask application factory and JSON API.
- `phishguard/views.py` — page routes and CSV report.
- `phishguard/detection.py` — URL validation and risk scoring.
- `phishguard/database.py` — SQLite schema, queries, and persistence.
- `phishguard/quiz.py` — quiz content and server-side scoring.
- `phishguard/templates/` — shared layout and page templates.
- `phishguard/static/css/styles.css` — responsive visual design.
- `phishguard/static/js/` — scanner, charts, and locally bundled Chart.js.
- `tests/` — detector, database, quiz, and Flask route tests.
- `requirements.txt` — Python runtime dependency list.
