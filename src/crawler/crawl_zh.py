from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup

try:
    from .utils_http import build_session, fetch_html, normalize_url, polite_sleep, safe_filename, write_text
except ImportError:
    from utils_http import build_session, fetch_html, normalize_url, polite_sleep, safe_filename, write_text


DEFAULT_SEEDS = [
    "http://www.people.com.cn/",
    "http://politics.people.com.cn/",
    "http://society.people.com.cn/",
]

ALLOWED_DOMAINS = {
    "people.com.cn",
    "www.people.com.cn",
    "paper.people.com.cn",
    "politics.people.com.cn",
    "society.people.com.cn",
}

BLOCKED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".webp",
    ".pdf",
    ".zip",
    ".rar",
    ".mp3",
    ".mp4",
    ".avi",
    ".wmv",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
}


def is_valid_people_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    if parsed.netloc not in ALLOWED_DOMAINS:
        return False
    lower_path = parsed.path.lower()
    return not any(lower_path.endswith(ext) for ext in BLOCKED_EXTENSIONS)


def extract_people_text(html: str, base_url: str) -> tuple[str, str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled"

    article_candidates = [
        "div#rwb_zw",
        "div.rm_txt_con",
        "div.box_con",
        "div.content",
        "article",
    ]
    container = None
    for css in article_candidates:
        node = soup.select_one(css)
        if node:
            container = node
            break
    if container is None:
        container = soup

    paragraphs = container.select("p")
    if paragraphs:
        text = "\n".join(p.get_text(" ", strip=True) for p in paragraphs if p.get_text(" ", strip=True))
    else:
        text = container.get_text("\n", strip=True)

    links: list[str] = []
    for a_tag in soup.select("a[href]"):
        href = a_tag.get("href")
        if not href:
            continue
        full = normalize_url(base_url, href)
        if full and is_valid_people_url(full):
            links.append(full)

    return title, text, links


def crawl(output_dir: Path, max_pages: int, delay: float, timeout: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    meta_path = output_dir / "metadata.jsonl"

    session = build_session()
    queue: deque[str] = deque(DEFAULT_SEEDS)
    visited: set[str] = set()
    saved = 0

    with meta_path.open("w", encoding="utf-8") as meta_fp:
        while queue and saved < max_pages:
            url = queue.popleft()
            if url in visited or not is_valid_people_url(url):
                continue
            visited.add(url)

            html = fetch_html(session, url, timeout=timeout)
            if not html:
                continue

            title, text, links = extract_people_text(html, base_url=url)
            if len(text) < 120:
                continue

            filename = safe_filename(url, prefix="zh")
            write_text(output_dir / filename, f"{title}\n\n{text}\n")
            meta_fp.write(json.dumps({"url": url, "title": title, "file": filename}, ensure_ascii=False) + "\n")
            saved += 1
            print(f"[ZH] saved {saved}/{max_pages}: {title}")

            for link in links:
                if link not in visited and len(queue) < max_pages * 30:
                    queue.append(link)

            polite_sleep(delay)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crawl Chinese texts from people.com.cn.")
    parser.add_argument("--output-dir", type=str, default="data/raw/zh", help="Output directory for raw Chinese texts")
    parser.add_argument("--max-pages", type=int, default=200, help="Maximum number of pages to save")
    parser.add_argument("--delay", type=float, default=0.1, help="Delay (seconds) between requests")
    parser.add_argument("--timeout", type=int, default=12, help="HTTP timeout in seconds")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    crawl(
        output_dir=Path(args.output_dir),
        max_pages=args.max_pages,
        delay=args.delay,
        timeout=args.timeout,
    )