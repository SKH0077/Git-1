# Git-1 Crawler

A polite, single-file Python web crawler. Same-domain BFS, respects `robots.txt`, rate-limited.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python crawler.py https://example.com --max-pages 50 --max-depth 3 --delay 1.0 --out crawl.jsonl
```

### Flags

| Flag | Default | Purpose |
| --- | --- | --- |
| `--max-pages` | 50 | Stop after N pages written |
| `--max-depth` | 3 | BFS depth from start URL |
| `--delay` | 1.0 | Seconds between requests |
| `--out` | `crawl.jsonl` | Output JSONL path |

## Output

Each line of the output file is a JSON record:

```json
{
  "url": "https://example.com/about",
  "status": 200,
  "depth": 1,
  "title": "About — Example",
  "h1": "About us",
  "text_excerpt": "First 500 chars of visible text...",
  "links": ["https://example.com/contact", "..."]
}
```

Failed fetches are written as `{"url": "...", "depth": N, "error": "..."}`.

## Notes

- Stays on the start domain (and its subdomains).
- Skips assets (images, PDFs, CSS, JS, fonts, archives, video).
- Sends `User-Agent: Git-1-Crawler/0.1`.
- For JS-rendered sites, swap requests for Playwright.
