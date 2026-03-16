from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

from bs4 import BeautifulSoup

try:
    from .utils_http import build_session, fetch_html, normalize_url, polite_sleep, safe_filename, write_text
except ImportError:
    from utils_http import build_session, fetch_html, normalize_url, polite_sleep, safe_filename, write_text


DEFAULT_SEEDS = [
    "https://en.wikipedia.org/wiki/Natural_language_processing",
    "https://en.wikipedia.org/wiki/Information_theory",
    "https://en.wikipedia.org/wiki/Artificial_intelligence",
]


def is_valid_wiki_article(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    if parsed.netloc != "en.wikipedia.org":
        return False
    if not parsed.path.startswith("/wiki/"):
        return False
    page = parsed.path[len("/wiki/") :]
    if not page or ":" in page:
        return False
    return True


def extract_wiki_text(html: str) -> tuple[str, str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled"

    container = soup.select_one("div.mw-parser-output")
    paragraphs = container.select("p") if container else soup.select("p")
    text = "\n".join(p.get_text(" ", strip=True) for p in paragraphs if p.get_text(" ", strip=True))

    links: list[str] = []
    scope = container if container else soup
    for a_tag in scope.select("a[href]"):
        href = a_tag.get("href")
        if not href:
            continue
        full = normalize_url("https://en.wikipedia.org", href)
        if full and is_valid_wiki_article(full):
            links.append(full)

    return title, text, links


def load_seed_urls(seed_file: str | None) -> Iterable[str]:
    if not seed_file:
        return DEFAULT_SEEDS
    path = Path(seed_file)
    if not path.exists():
        return DEFAULT_SEEDS
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return lines or DEFAULT_SEEDS


def crawl(
    output_dir: Path,
    max_pages: int,
    delay: float,
    timeout: int,
    seed_file: str | None,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    meta_path = output_dir / "metadata.jsonl"

    session = build_session()
    queue: deque[str] = deque([u for u in load_seed_urls(seed_file) if is_valid_wiki_article(u)])
    visited: set[str] = set()
    saved = 0

    with meta_path.open("w", encoding="utf-8") as meta_fp:
        while queue and saved < max_pages:
            url = queue.popleft()
            if url in visited:
                continue
            visited.add(url)

            html = fetch_html(session, url, timeout=timeout)
            if not html:
                continue

            title, text, links = extract_wiki_text(html)
            if len(text) < 200:
                continue

            filename = safe_filename(url, prefix="en")
            write_text(output_dir / filename, f"{title}\n\n{text}\n")
            meta_fp.write(json.dumps({"url": url, "title": title, "file": filename}, ensure_ascii=False) + "\n")
            saved += 1
            print(f"[EN] saved {saved}/{max_pages}: {title}")

            for link in links:
                if link not in visited and len(queue) < max_pages * 20:
                    queue.append(link)

            polite_sleep(delay)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crawl English texts from Wikipedia.")
    parser.add_argument("--output-dir", type=str, default="data/raw/en", help="Output directory for raw English texts")
    parser.add_argument("--max-pages", type=int, default=200, help="Maximum number of pages to save")
    parser.add_argument("--delay", type=float, default=0.1, help="Delay (seconds) between requests")
    parser.add_argument("--timeout", type=int, default=12, help="HTTP timeout in seconds")
    parser.add_argument("--seed-file", type=str, default=None, help="Optional seed URL file, one URL per line")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    crawl(
        output_dir=Path(args.output_dir),
        max_pages=args.max_pages,
        delay=args.delay,
        timeout=args.timeout,
        seed_file=args.seed_file,
    )