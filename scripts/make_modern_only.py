"""Generate the classic-format entry file for new entries that exist only as a modern translation.

A modern-only entry is a <slug>.modern.md whose front matter has ``modern_only: true`` plus the
entry metadata (era_dir is implied by its location). Once its status is approved/revised, this
script writes the sibling <slug>.md that the rest of the tooling treats as the entry. The
.modern.md stays the single source of truth; re-run this script after editing it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import ERA_LABELS, format_verse_markdown, load_authors, save_authors
from validate import MODERN_PUBLISHED, MODERN_SUFFIX, POEMS_DIR, parse_modern_file

NEEDED = ["author_dates", "date", "origin", "tradition", "gender", "bio"]


def q(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def main() -> int:
    authors = load_authors()
    made = 0
    for mp in sorted(POEMS_DIR.rglob("*" + MODERN_SUFFIX)):
        parsed = parse_modern_file(mp)
        meta = parsed["meta"]
        if not meta.get("modern_only") or meta.get("status") not in MODERN_PUBLISHED:
            continue
        known = authors.get(meta["author"])
        if known:
            # An author already in the anthology keeps one set of metadata everywhere.
            meta.update(
                author_dates=known["dates"],
                origin=known["origin"],
                tradition=known["tradition"],
                gender=known["gender"],
                bio=known["bio"],
            )
        missing = [k for k in NEEDED if not meta.get(k)]
        if missing:
            print(f"SKIP {mp}: missing {missing}")
            continue
        era_dir = mp.relative_to(POEMS_DIR).parts[0]
        verse_md, count = format_verse_markdown(parsed["verse"].splitlines())
        lang = meta["original_language"]
        source = f"New translation from the {lang} original ({meta['original_source']})"
        fm = [
            "---",
            f"title: {q(meta['title'])}",
            f"author: {q(meta['author'])}",
            f"author_dates: {q(meta['author_dates'])}",
            f"era: {q(ERA_LABELS[era_dir])}",
            f"date: {q(str(meta['date']))}",
            f"origin: {q(meta['origin'])}",
            f"tradition: {q(meta['tradition'])}",
            f"gender: {q(meta['gender'])}",
            f"original_language: {q(lang)}",
            f"translator: {q(meta['translator'])}",
            f"source: {q(source)}",
            'copyright_status: "public_domain"',
            f"is_collection: {'true' if meta.get('is_collection') else 'false'}",
            f"is_excerpt: {'true' if meta.get('is_excerpt') else 'false'}",
            f"verse_lines: {count}",
            "modern_only: true",
            *([f"line_limit_exception: {q(meta['line_limit_exception'])}"] if meta.get("line_limit_exception") else []),
            "---",
            "",
            f"# {meta['title']}",
            "",
            f"**Poet:** {meta['author']} ({meta['author_dates']})  ",
            f"**Origin:** {meta['origin']} · **Date:** {meta['date']}  ",
            f"**Translation:** Translated from {lang} by {meta['translator']}  ",
            f"**Source:** {source}",
            "",
            verse_md,
        ]
        if meta.get("editorial_note"):
            fm += ["", f"**Editorial Note:** {meta['editorial_note']}"]
        fm += ["", "---", "", f"**About the Poet:** {meta['bio']}", ""]
        target = mp.with_name(mp.name[: -len(MODERN_SUFFIX)] + ".md")
        target.write_text("\n".join(fm), encoding="utf-8")
        made += 1
        if meta["author"] not in authors:
            authors[meta["author"]] = {
                "dates": meta["author_dates"],
                "origin": meta["origin"],
                "tradition": meta["tradition"],
                "gender": meta["gender"],
                "bio": meta["bio"],
            }
    save_authors(authors)
    print(f"Generated {made} modern-only entry files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
