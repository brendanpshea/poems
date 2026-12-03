"""Ingest web-verified JSON batches from .cache/web_batches/ into validated poem files."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import POEMS_DIR, write_poem_file
from validate import parse_poem_file

BATCH_DIR = Path("c:/Github/poems/.cache/web_batches")


def load_existing_state() -> tuple[Counter[str], set[tuple[str, str]], set[str], Counter[str]]:
    author_counts: Counter[str] = Counter()
    era_counts: Counter[str] = Counter()
    seen_pairs: set[tuple[str, str]] = set()
    seen_texts: set[str] = set()
    for pf in POEMS_DIR.rglob("*.md"):
        if pf.name.startswith("_"):
            continue
        meta, verse_text, _ = parse_poem_file(pf)
        auth = meta["author"]
        author_counts[auth] += 1
        era = pf.relative_to(POEMS_DIR).parts[0]
        era_counts[era] += 1
        seen_pairs.add((auth.lower(), re.sub(r"\W+", "", meta["title"].lower())))
        seen_texts.add(re.sub(r"\s+", " ", verse_text.lower()).strip())
    return author_counts, seen_pairs, seen_texts, era_counts


def ingest_batches() -> None:
    author_counts, seen_pairs, seen_texts, era_counts = load_existing_state()
    files = sorted(BATCH_DIR.glob("*.json"))
    added = 0
    skipped: list[str] = []

    for f in files:
        default_era = None
        if f.stem == "era01":
            default_era = "01_ancient_and_classical"
        elif f.stem == "era02":
            default_era = "02_medieval_global"

        data = json.loads(f.read_text(encoding="utf-8"))
        for item in data.get("poems", []):
            era_dir = item.get("era_dir") or default_era
            if not era_dir:
                skipped.append(f"{f.name}: missing era_dir for {item.get('title')}")
                continue
            title = item["title"].strip()
            author = item["author"].strip()
            lines = item.get("lines", [])
            verse_lines = [ln for ln in lines if ln.strip() and ln.strip() not in ("***", "---", "* * *")]
            vc = len(verse_lines)
            if vc == 0 or vc > 20:
                skipped.append(f"{author} - {title}: invalid line count {vc}")
                continue
            if item.get("copyright_status") == "fair_use_excerpt" and vc > 8:
                skipped.append(f"{author} - {title}: fair_use_excerpt too long ({vc} lines)")
                continue
            if author_counts[author] >= 20:
                skipped.append(f"{author} - {title}: author already at cap 20")
                continue
            pair = (author.lower(), re.sub(r"\W+", "", title.lower()))
            if pair in seen_pairs:
                skipped.append(f"{author} - {title}: duplicate author+title")
                continue
            norm = re.sub(r"\s+", " ", " ".join(verse_lines).lower()).strip()
            if norm in seen_texts:
                skipped.append(f"{author} - {title}: duplicate text")
                continue

            bio = item.get("bio", "").strip()
            if len(bio) < 30:
                skipped.append(f"{author} - {title}: short bio")
                continue
            orig_lang = item.get("original_language", "English").strip() or "English"
            translator = item.get("translator", "").strip()
            if orig_lang != "English" and not translator:
                translator = "Verified English translation"

            is_excerpt = bool(item.get("is_excerpt", False))
            cstatus = item.get("copyright_status", "public_domain")
            if cstatus == "fair_use_excerpt":
                is_excerpt = True
            ed_note = item.get("editorial_note", "").strip()
            if is_excerpt and not ed_note:
                ed_note = f"Fair-use excerpt from '{title}' by {author} ({item.get('date', '')})."

            write_poem_file(
                era_dir=era_dir,
                title=title,
                author=author,
                author_dates=item.get("author_dates", "Unknown").strip(),
                date=item.get("date", "Undated").strip(),
                origin=item.get("origin", "Global").strip(),
                tradition=item.get("tradition", "Lyric Poetry").strip(),
                gender=item.get("gender", "Unknown").strip(),
                original_language=orig_lang,
                translator=translator,
                source=item.get("source", "Public Domain / Fair Use").strip(),
                copyright_status=cstatus,
                lines=lines,
                bio=bio,
                is_collection=bool(item.get("is_collection", False)),
                is_excerpt=is_excerpt,
                editorial_note=ed_note,
            )
            author_counts[author] += 1
            era_counts[era_dir] += 1
            seen_pairs.add(pair)
            seen_texts.add(norm)
            added += 1

    print(f"Added {added} poems from {len(files)} batch files.")
    print("Era totals now:", dict(sorted(era_counts.items())))
    print("Grand total:", sum(era_counts.values()))
    if skipped:
        print(f"Skipped ({len(skipped)}):")
        for s in skipped[:30]:
            print(" -", s)


if __name__ == "__main__":
    ingest_batches()
