"""Shared helpers for sourcing, caching, formatting, and writing anthology entries."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POEMS_DIR = ROOT / "poems"
AUTHORS_FILE = ROOT / "authors.json"
CACHE_DIR = ROOT / ".cache"

USER_AGENT = "AnthologyBuilder/1.0 (https://example.org; anthology-research@example.org)"

ERA_LABELS = {
    "01_ancient_and_classical": "Ancient & Classical (1000 BCE – 500 CE)",
    "02_medieval_global": "Medieval Global (500 – 1500 CE)",
    "03_early_modern": "Early Modern & Renaissance (1500 – 1700 CE)",
    "04_eighteenth_century": "Eighteenth Century (1700 – 1800 CE)",
    "05_nineteenth_century": "Nineteenth Century (1800 – 1900 CE)",
    "06_early_twentieth_century": "Early Twentieth Century (1901 – 1930 CE)",
    "07_mid_to_contemporary": "Mid-Twentieth Century to Contemporary (1931 – Present)",
}


def slugify(text: str, max_len: int = 70) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(s) > max_len:
        s = s[:max_len].rstrip("-")
    return s or "untitled"


def fetch_json(url: str, min_delay: float = 0.25) -> dict | list:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = slugify(url, max_len=120) + "_" + str(abs(hash(url)) % 1000000) + ".json"
    cache_path = CACHE_DIR / key
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))

    for attempt in range(5):
        time.sleep(min_delay)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)
            cache_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Failed to fetch after retries: {url}")


def fetch_wikisource_wikitext(title: str) -> str:
    qs = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
            "format": "json",
            "formatversion": "2",
        }
    )
    data = fetch_json("https://en.wikisource.org/w/api.php?" + qs, min_delay=0.35)
    pages = data.get("query", {}).get("pages", [])
    if not pages or "missing" in pages[0]:
        return ""
    revs = pages[0].get("revisions", [])
    if not revs:
        return ""
    return revs[0].get("slots", {}).get("main", {}).get("content", "")


def fetch_wikisource_html(title: str) -> str:
    qs = urllib.parse.urlencode(
        {
            "action": "parse",
            "page": title,
            "prop": "text",
            "redirects": "1",
            "format": "json",
            "formatversion": "2",
        }
    )
    data = fetch_json("https://en.wikisource.org/w/api.php?" + qs, min_delay=0.35)
    return data.get("parse", {}).get("text", "")


def fetch_wikipedia_summary(title: str) -> str:
    encoded = urllib.parse.quote(title.replace(" ", "_"))
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    try:
        data = fetch_json(url, min_delay=0.2)
        return data.get("extract", "")
    except Exception:
        return ""


def load_authors() -> dict:
    if AUTHORS_FILE.exists():
        return json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
    return {}


def save_authors(authors: dict) -> None:
    AUTHORS_FILE.write_text(
        json.dumps(authors, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def format_verse_markdown(lines: list[str]) -> tuple[str, int]:
    """Format list of raw lines (empty string = stanza break) into Markdown with trailing spaces."""
    # Trim leading/trailing empty lines and collapse multiple blank lines
    cleaned: list[str] = []
    prev_blank = True
    for raw in lines:
        s = raw.rstrip()
        if not s.strip():
            if not prev_blank:
                cleaned.append("")
            prev_blank = True
        else:
            cleaned.append(s)
            prev_blank = False
    while cleaned and cleaned[-1] == "":
        cleaned.pop()

    verse_count = sum(1 for ln in cleaned if ln.strip() and ln.strip() not in ("***", "---", "* * *"))

    out: list[str] = []
    for i, ln in enumerate(cleaned):
        if ln == "":
            out.append("")
        else:
            next_is_line = i + 1 < len(cleaned) and cleaned[i + 1] != ""
            out.append(ln + ("  " if next_is_line else ""))
    return "\n".join(out), verse_count


def write_poem_file(
    *,
    era_dir: str,
    title: str,
    author: str,
    author_dates: str,
    date: str,
    origin: str,
    tradition: str,
    gender: str,
    original_language: str,
    translator: str,
    source: str,
    copyright_status: str,
    lines: list[str],
    bio: str,
    is_collection: bool = False,
    is_excerpt: bool = False,
    editorial_note: str = "",
) -> Path:
    """Write a single validated poem markdown file and register author in authors.json."""
    verse_md, verse_count = format_verse_markdown(lines)
    if verse_count == 0 or verse_count > 22:
        raise ValueError(f"Invalid verse_count={verse_count} for {author} - {title}")

    author_slug = slugify(author, 50)
    poem_slug = slugify(title, 65)
    target_dir = POEMS_DIR / era_dir / author_slug
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"{poem_slug}.md"

    fm = [
        "---",
        f"title: {json.dumps(title, ensure_ascii=False)}",
        f"author: {json.dumps(author, ensure_ascii=False)}",
        f"author_dates: {json.dumps(author_dates, ensure_ascii=False)}",
        f"era: {json.dumps(ERA_LABELS[era_dir], ensure_ascii=False)}",
        f"date: {json.dumps(date, ensure_ascii=False)}",
        f"origin: {json.dumps(origin, ensure_ascii=False)}",
        f"tradition: {json.dumps(tradition, ensure_ascii=False)}",
        f"gender: {json.dumps(gender, ensure_ascii=False)}",
        f"original_language: {json.dumps(original_language, ensure_ascii=False)}",
        f"translator: {json.dumps(translator, ensure_ascii=False)}",
        f"source: {json.dumps(source, ensure_ascii=False)}",
        f"copyright_status: {json.dumps(copyright_status, ensure_ascii=False)}",
        f"is_collection: {'true' if is_collection else 'false'}",
        f"is_excerpt: {'true' if is_excerpt else 'false'}",
        f"verse_lines: {verse_count}",
        "---",
    ]

    body = [
        f"# {title}",
        "",
        f"**Poet:** {author} ({author_dates})  ",
        f"**Origin:** {origin} · **Date:** {date}  ",
    ]
    if original_language != "English" and translator:
        body.append(f"**Translation:** Translated from {original_language} by {translator}  ")
    body.append(f"**Source:** {source}")
    body.append("")
    body.append(verse_md)
    if editorial_note:
        body.append("")
        body.append(f"**Editorial Note:** {editorial_note}")
    body.append("")
    body.append("---")
    body.append("")
    body.append(f"**About the Poet:** {bio}")
    body.append("")

    target_path.write_text("\n".join(fm + [""] + body), encoding="utf-8")

    authors = load_authors()
    if author not in authors:
        authors[author] = {
            "dates": author_dates,
            "origin": origin,
            "tradition": tradition,
            "gender": gender,
            "bio": bio,
        }
        save_authors(authors)

    return target_path
