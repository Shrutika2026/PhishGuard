"""Flask entry point for the PhishGuard web application."""

from __future__ import annotations

import os

from flask import Flask, jsonify, request

from phishguard.database import get_recent_scans, init_db, save_scan
from phishguard.detection import analyze_url
from phishguard.views import pages


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="phishguard/templates",
        static_folder="phishguard/static",
    )
    app.config.from_mapping(
        SECRET_KEY="local-development-only",
        DATABASE=os.path.join(app.instance_path, "phishguard.sqlite3"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    init_db(app.config["DATABASE"])
    app.register_blueprint(pages)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/api/scan")
    def scan():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or "url" not in payload:
            return jsonify({"error": "Send a JSON object with a 'url' field."}), 400

        try:
            result = analyze_url(payload["url"])
        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        return jsonify(save_scan(app.config["DATABASE"], result))

    @app.get("/api/history")
    def history():
        return jsonify({"scans": get_recent_scans(app.config["DATABASE"])})

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
