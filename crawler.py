#!/usr/bin/env python3
"""Same-domain web crawler. Polite by default: respects robots.txt and rate-limits.

Usage:
    python crawler.py <start_url> [--max-pages N] [--max-depth N] [--delay SEC] [--out FILE]

Outputs JSONL (one record per page) with: url, status, depth, title, h1, text_excerpt, links.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "Git-1-Crawler/0.1 (+https://github.com/SKH0077/Git-1)"
SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico",
    ".zip", ".tar", ".gz", ".rar", ".mp4", ".mp3", ".mov", ".avi",
    ".css", ".js", ".woff", ".woff2", ".ttf", ".eot",
)


def normalize(url: str) -> str:
    url, _ = urldefrag(url)
    return url.rstrip("/")


def same_domain(url: str, root_host: str) -> bool:
    host = urlparse(url).netloc.lower()
    return host == root_host or host.endswith("." + root_host)


def load_robots(root: str) -> RobotFileParser:
    rp = RobotFileParser()
    parsed = urlparse(root)
    rp.set_url(f"{parsed.scheme}://{parsed.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        pass
    return rp


def extract(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string.strip() if soup.title and soup.title.string else "")
    h1 = soup.h1.get_text(strip=True) if soup.h1 else ""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    links = []
    seen = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"])
        href = normalize(href)
        if href in seen:
            continue
        seen.add(href)
        links.append(href)
    return {"title": title, "h1": h1, "text_excerpt": text[:500], "links": links}


def crawl_iter(start_url: str, max_pages: int, max_depth: int, delay: float, deadline: float | None = None):
    """Yield one record per page as crawling progresses. Stops at max_pages, deadline, or empty queue."""
    root_host = urlparse(start_url).netloc.lower()
    if not root_host:
        raise ValueError(f"Invalid start URL: {start_url}")
    robots = load_robots(start_url)

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    queue: deque[tuple[str, int]] = deque([(normalize(start_url), 0)])
    visited: set[str] = set()
    pages_yielded = 0

    while queue and pages_yielded < max_pages:
        if deadline and time.monotonic() > deadline:
            break
        url, depth = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        if not robots.can_fetch(USER_AGENT, url):
            continue
        if url.lower().endswith(SKIP_EXTENSIONS):
            continue

        try:
            resp = session.get(url, timeout=10, allow_redirects=True)
        except requests.RequestException as e:
            yield {"url": url, "depth": depth, "error": str(e)}
            continue

        content_type = resp.headers.get("Content-Type", "")
        if "html" not in content_type.lower():
            continue

        data = extract(resp.text, resp.url)
        record = {
            "url": resp.url,
            "status": resp.status_code,
            "depth": depth,
            "title": data["title"],
            "h1": data["h1"],
            "text_excerpt": data["text_excerpt"],
            "links": data["links"],
        }
        yield record
        pages_yielded += 1

        if depth < max_depth:
            for link in data["links"]:
                if link not in visited and same_domain(link, root_host):
                    queue.append((link, depth + 1))

        time.sleep(delay)


def crawl(start_url: str, max_pages: int, max_depth: int, delay: float, out_path: str) -> None:
    pages_written = 0
    with open(out_path, "w", encoding="utf-8") as fout:
        for record in crawl_iter(start_url, max_pages, max_depth, delay):
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")
            fout.flush()
            if "error" not in record:
                pages_written += 1
                print(f"[{pages_written}/{max_pages}] depth={record['depth']} {record['status']} {record['url']}", flush=True)
    print(f"Done. Wrote {pages_written} pages to {out_path}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description="Polite same-domain web crawler.")
    p.add_argument("start_url", help="URL to start crawling from")
    p.add_argument("--max-pages", type=int, default=50)
    p.add_argument("--max-depth", type=int, default=3)
    p.add_argument("--delay", type=float, default=1.0, help="Seconds between requests")
    p.add_argument("--out", default="crawl.jsonl", help="Output JSONL file")
    args = p.parse_args()
    crawl(args.start_url, args.max_pages, args.max_depth, args.delay, args.out)


if __name__ == "__main__":
    main()
