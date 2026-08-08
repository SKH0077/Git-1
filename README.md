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

## Web UI

A Flask app exposes the crawler in the browser:

```bash
.venv/bin/python app.py
# open http://localhost:8000
```

Web crawls are capped (10 pages, depth 2, 45s budget) to fit free-tier request timeouts.

### Deploy to Render

1. Go to https://render.com → New → Blueprint
2. Connect the `SKH0077/Git-1` repo
3. Render detects `render.yaml` and provisions a free web service
4. After ~2 min you'll get a public URL like `https://git-1-crawler.onrender.com`

Note: Render free tier sleeps after 15 min of inactivity (first request after sleep takes ~30s to wake).

## MCP servers

`.mcp.json` registers the [Exa](https://exa.ai) search MCP server for this project. The key is read from
the environment, never committed:

```bash
export EXA_API_KEY=your-exa-api-key
```

Claude Code picks up `.mcp.json` on startup and prompts once to approve the server. Verify with:

```bash
claude mcp list
```

## Notes

- Stays on the start domain (and its subdomains).
- Skips assets (images, PDFs, CSS, JS, fonts, archives, video).
- Sends `User-Agent: Git-1-Crawler/0.1`.
- For JS-rendered sites, swap requests for Playwright.
