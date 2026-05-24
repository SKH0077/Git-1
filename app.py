"""Flask web UI for the crawler.

Renders a form, runs a capped crawl synchronously, returns a results table.
Capped tightly (10 pages, depth 2, ~50s budget) to fit free-tier request timeouts.
"""
from __future__ import annotations

import os
import time
from urllib.parse import urlparse

from flask import Flask, render_template, request

from crawler import crawl_iter

MAX_PAGES_CAP = 10
MAX_DEPTH_CAP = 2
DEADLINE_SECONDS = 45
DEFAULT_DELAY = 0.5

app = Flask(__name__)


def _validate_url(url: str) -> str | None:
    if not url:
        return "Please enter a URL."
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return "URL must start with http:// or https://"
    if not parsed.netloc:
        return "URL is missing a hostname."
    return None


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template(
            "index.html",
            max_pages_cap=MAX_PAGES_CAP,
            max_depth_cap=MAX_DEPTH_CAP,
        )

    url = (request.form.get("url") or "").strip()
    try:
        max_pages = min(int(request.form.get("max_pages") or 5), MAX_PAGES_CAP)
        max_depth = min(int(request.form.get("max_depth") or 1), MAX_DEPTH_CAP)
    except ValueError:
        max_pages, max_depth = 5, 1

    error = _validate_url(url)
    if error:
        return render_template(
            "index.html",
            error=error,
            max_pages_cap=MAX_PAGES_CAP,
            max_depth_cap=MAX_DEPTH_CAP,
            url=url,
        )

    start = time.monotonic()
    deadline = start + DEADLINE_SECONDS
    records = []
    try:
        for rec in crawl_iter(url, max_pages, max_depth, DEFAULT_DELAY, deadline=deadline):
            records.append(rec)
    except Exception as e:
        return render_template(
            "index.html",
            error=f"Crawl failed: {e}",
            max_pages_cap=MAX_PAGES_CAP,
            max_depth_cap=MAX_DEPTH_CAP,
            url=url,
        )

    elapsed = time.monotonic() - start
    return render_template(
        "index.html",
        records=records,
        url=url,
        max_pages=max_pages,
        max_depth=max_depth,
        elapsed=f"{elapsed:.1f}",
        max_pages_cap=MAX_PAGES_CAP,
        max_depth_cap=MAX_DEPTH_CAP,
    )


@app.route("/healthz")
def healthz():
    return {"ok": True}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=False)
