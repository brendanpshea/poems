"""Compile all individual poem markdown files into ANTHOLOGY.md."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from validate import ERA_DIRS, classic_files, count_verse_lines, modern_for, parse_poem_file

ROOT = Path(__file__).resolve().parent.parent
POEMS_DIR = ROOT / "poems"
AUTHORS_FILE = ROOT / "authors.json"
OUT_FILE = ROOT / "ANTHOLOGY.md"

ERA_TITLES = {
    "01_ancient_and_classical": "Part I: Ancient & Classical World (c. 1000 BCE – 500 CE)",
    "02_medieval_global": "Part II: Medieval Global Traditions (500 – 1500 CE)",
    "03_early_modern": "Part III: Early Modern & Renaissance (1500 – 1700 CE)",
    "04_eighteenth_century": "Part IV: The Eighteenth Century (1700 – 1800 CE)",
    "05_nineteenth_century": "Part V: The Nineteenth Century (1800 – 1900 CE)",
    "06_early_twentieth_century": "Part VI: Early Twentieth Century (1901 – 1930 CE)",
    "07_mid_to_contemporary": "Part VII: Mid-Twentieth Century to Contemporary (1931 – Present)",
}


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def compile_anthology() -> None:
    authors_db = json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
    era_poems: dict[str, list[tuple[Path, dict, str, str]]] = {e: [] for e in ERA_DIRS}

    for era in ERA_DIRS:
        edir = POEMS_DIR / era
        if not edir.exists():
            continue
        for pf in classic_files(edir):
            meta, verse_text, bio_section = parse_poem_file(pf)
            # Extract editorial note if present
            raw_text = pf.read_text(encoding="utf-8")
            ed_match = re.search(r"(\*\*Editorial Note:\*\*.*?)(?:\n---|\Z)", raw_text, re.DOTALL)
            ed_note = ed_match.group(1).strip() if ed_match else ""
            era_poems[era].append((pf, meta, verse_text, ed_note))

    # Sort poems within each era by author_sort / author then title
    for era in ERA_DIRS:
        era_poems[era].sort(key=lambda item: (item[1]["author"].lower(), item[1]["title"].lower()))

    total = sum(len(v) for v in era_poems.values())
    all_items = [item for era in ERA_DIRS for item in era_poems[era]]
    author_counts = Counter(item[1]["author"] for item in all_items)
    gender_counts = Counter(item[1].get("gender", "Unknown") for item in all_items)
    lang_counts = Counter(item[1].get("original_language", "English") for item in all_items)
    origin_counts = Counter(item[1].get("origin", "Unknown") for item in all_items)
    post_1900 = len(era_poems["06_early_twentieth_century"]) + len(era_poems["07_mid_to_contemporary"])

    lines: list[str] = []
    lines.append("# A Global Anthology of 1,445 Lyric Poems (1000 BCE – Present)\n")
    lines.append(
        "> *Compiled from individual poem files across seven historical eras, representing diverse global traditions, languages (in English or verified English translation), and voices.*\n"
    )
    lines.append("## Editorial Principles\n")
    lines.append("- **Scope:** 1,445 lyric poems and substantial long-poem, saga, and verse-drama excerpts spanning ~1000 BCE to the 21st century.")
    lines.append("- **Brevity:** Every entry is at most 20 verse lines (including short-form sets of ~3 haiku, tanka, or fragments).")
    lines.append("- **Breadth:** No author appears more than 20 times (with an explicit allowance up to 35 for William Shakespeare's sonnets and dramatic speeches), reserved only for major canonical figures.")
    lines.append("- **Copyright & Fair Use:** Pre-1931 publications and verified public-domain/open-license works appear in full; post-1930 copyrighted works appear strictly as brief, clearly safe fair-use excerpts with editorial context.")
    lines.append("- **Biographies:** Short verified biographies are provided for every poet in each individual file and in the Biographical Index below.\n")

    lines.append("## Anthology Statistics\n")
    lines.append(f"- **Total Poems:** {total}")
    lines.append(f"- **Unique Poets:** {len(author_counts)}")
    lines.append(f"- **Post-1900 Poems:** {post_1900} ({(post_1900 / total * 100) if total else 0:.1f}%)")
    lines.append(f"- **Original Languages Represented:** {len(lang_counts)}")
    lines.append(f"- **Cultures / Regions Represented:** {len(origin_counts)}")
    lines.append(f"- **Gender Breakdown:** {', '.join(f'{k}: {v}' for k, v in gender_counts.most_common())}\n")

    lines.append("| Era | Poems |")
    lines.append("| --- | ---: |")
    for era in ERA_DIRS:
        lines.append(f"| [{ERA_TITLES[era]}](#{slugify(ERA_TITLES[era])}) | {len(era_poems[era])} |")
    lines.append("| [Biographical Index of Poets](#biographical-index-of-poets) | " + str(len(author_counts)) + " |\n")

    num = 0
    author_poem_nums: dict[str, list[int]] = {}
    for era in ERA_DIRS:
        lines.append(f"---\n\n## {ERA_TITLES[era]}\n")
        for pf, meta, verse_text, ed_note in era_poems[era]:
            num += 1
            author = meta["author"]
            author_poem_nums.setdefault(author, []).append(num)
            lines.append(f"### {num:04d}. {meta['title']}\n")
            header_parts = [f"**Poet:** {author} ({meta['author_dates']})"]
            header_parts.append(f"**Origin:** {meta['origin']}")
            header_parts.append(f"**Date:** {meta['date']}")
            if meta.get("original_language", "English") != "English" and meta.get("translator"):
                header_parts.append(
                    f"**Translation:** From {meta['original_language']} by {meta['translator']}"
                )
            lines.append(" · ".join(header_parts) + "  ")
            lines.append(f"*Source: {meta['source']}*\n")
            lines.append(verse_text + "\n")
            if ed_note:
                lines.append(ed_note + "\n")
            modern = None if meta.get("modern_only") else modern_for(pf)
            if modern:
                mm = modern["meta"]
                modern_verse = "\n".join(
                    ln + "  " if ln.strip() else ln for ln in modern["verse"].splitlines()
                )
                lines.append(f"**Modern translation: {mm['title']}** · {mm['translator']}\n")
                lines.append(modern_verse + "\n")
                lines.append(f"*Translator's note: {modern['note']}*\n")

    lines.append("---\n\n## Biographical Index of Poets\n")
    for author in sorted(author_counts.keys(), key=lambda s: s.lower()):
        info = authors_db.get(author, {})
        dates = info.get("dates", "")
        origin = info.get("origin", "")
        bio = info.get("bio", "")
        nums = ", ".join(f"#{n:04d}" for n in author_poem_nums.get(author, []))
        lines.append(f"- **{author}** ({dates}; {origin}) — {bio} *Poems: {nums}*")

    OUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Compiled {total} poems into {OUT_FILE}")


if __name__ == "__main__":
    compile_anthology()
