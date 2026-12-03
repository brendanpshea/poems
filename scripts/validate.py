"""Validate all individual poem files and authors.json against anthology rules."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POEMS_DIR = ROOT / "poems"
AUTHORS_FILE = ROOT / "authors.json"

ERA_DIRS = [
    "01_ancient_and_classical",
    "02_medieval_global",
    "03_early_modern",
    "04_eighteenth_century",
    "05_nineteenth_century",
    "06_early_twentieth_century",
    "07_mid_to_contemporary",
]

REQUIRED_FRONTMATTER = {
    "title",
    "author",
    "author_dates",
    "era",
    "date",
    "origin",
    "original_language",
    "source",
    "copyright_status",
    "verse_lines",
}


def parse_poem_file(path: Path) -> tuple[dict, str, str]:
    """Parse YAML-like frontmatter, poem verse text, and author bio from a poem markdown file."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.DOTALL)
    if not m:
        raise ValueError(f"{path}: missing YAML frontmatter")

    fm_raw, body = m.group(1), m.group(2)
    meta: dict = {}
    for line in fm_raw.splitlines():
        if not line.strip() or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v.startswith('"') and v.endswith('"'):
            v = json.loads(v)
        elif v in ("true", "false"):
            v = v == "true"
        elif re.fullmatch(r"\d+", v):
            v = int(v)
        meta[k] = v

    # Split body at the poem/bio separator `---`
    parts = re.split(r"\n---\n", body, maxsplit=1)
    if len(parts) != 2:
        raise ValueError(f"{path}: missing '---' separator before About the Poet")

    header_and_verse, bio_section = parts[0].strip(), parts[1].strip()
    # Extract verse block: everything after the blank line following the metadata block (`**...**`)
    lines = header_and_verse.splitlines()
    # Find last header metadata line before the verse block
    last_meta_idx = -1
    for i, ln in enumerate(lines):
        if ln.startswith(("# ", "**Poet:**", "**Origin:**", "**Translation:**", "**Source:**")):
            last_meta_idx = i
    verse_lines_raw = lines[last_meta_idx + 1 :]
    # Strip leading/trailing blank lines and optional **Editorial Note:** at end
    verse_clean: list[str] = []
    for ln in verse_lines_raw:
        if ln.startswith("**Editorial Note:**"):
            break
        verse_clean.append(ln)
    verse_text = "\n".join(verse_clean).strip()
    return meta, verse_text, bio_section


def count_verse_lines(verse_text: str) -> int:
    """Count non-blank verse lines (excluding horizontal rule separators)."""
    count = 0
    for ln in verse_text.splitlines():
        s = ln.strip()
        if not s or s in ("***", "---", "* * *"):
            continue
        count += 1
    return count


AUTHOR_CAP_OVERRIDES = {
    "William Shakespeare": 35,
}


def validate(strict_total: bool = False) -> int:
    errors: list[str] = []
    authors_db: dict = {}
    if AUTHORS_FILE.exists():
        authors_db = json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))

    poem_files = sorted(POEMS_DIR.rglob("*.md"))
    author_counts: Counter[str] = Counter()
    era_counts: Counter[str] = Counter()
    gender_counts: Counter[str] = Counter()
    origin_counts: Counter[str] = Counter()
    lang_counts: Counter[str] = Counter()
    seen_pairs: set[tuple[str, str]] = set()
    seen_texts: dict[str, Path] = {}

    for pf in poem_files:
        if pf.name.startswith("_"):
            continue
        try:
            meta, verse_text, bio_section = parse_poem_file(pf)
        except Exception as exc:
            errors.append(str(exc))
            continue

        missing = REQUIRED_FRONTMATTER - set(meta.keys())
        if missing:
            errors.append(f"{pf}: missing frontmatter keys {sorted(missing)}")
            continue

        actual_lines = count_verse_lines(verse_text)
        if actual_lines == 0:
            errors.append(f"{pf}: empty poem verse")
        if actual_lines > 20:
            errors.append(f"{pf}: {actual_lines} verse lines exceeds limit of 20")
        if meta["verse_lines"] != actual_lines:
            errors.append(
                f"{pf}: frontmatter verse_lines={meta['verse_lines']} != actual={actual_lines}"
            )

        if meta.get("original_language", "English") != "English" and not meta.get("translator"):
            errors.append(f"{pf}: non-English poem missing translator")

        if "**About the Poet:**" not in bio_section or len(bio_section) < 40:
            errors.append(f"{pf}: missing or too-short About the Poet bio")

        if meta.get("copyright_status") == "fair_use_excerpt":
            if not meta.get("is_excerpt"):
                errors.append(f"{pf}: fair_use_excerpt must set is_excerpt: true")
            if actual_lines > 16:
                errors.append(
                    f"{pf}: fair-use excerpt has {actual_lines} lines (keep <= 16 lines for safety)"
                )

        author = meta["author"]
        title = meta["title"]
        author_counts[author] += 1
        rel_era = pf.relative_to(POEMS_DIR).parts[0]
        era_counts[rel_era] += 1
        gender_counts[meta.get("gender", "Unknown")] += 1
        origin_counts[meta.get("origin", "Unknown")] += 1
        lang_counts[meta.get("original_language", "English")] += 1

        pair = (author.lower(), re.sub(r"\W+", "", title.lower()))
        if pair in seen_pairs:
            errors.append(f"{pf}: duplicate author+title {author} / {title}")
        seen_pairs.add(pair)

        norm_text = re.sub(r"\s+", " ", verse_text.lower()).strip()
        if norm_text in seen_texts:
            errors.append(f"{pf}: duplicate verse text matches {seen_texts[norm_text]}")
        seen_texts[norm_text] = pf

        if authors_db and author not in authors_db:
            errors.append(f"{pf}: author '{author}' missing from authors.json")

    for author, cnt in author_counts.items():
        cap = AUTHOR_CAP_OVERRIDES.get(author, 20)
        if cnt > cap:
            errors.append(f"Author '{author}' has {cnt} poems (max {cap})")

    total = sum(author_counts.values())
    post_1900 = era_counts["06_early_twentieth_century"] + era_counts["07_mid_to_contemporary"]

    if strict_total and total != 1330:
        errors.append(f"Total poems is {total}, expected 1330")

    print(f"Total poems: {total}")
    print(f"Unique authors: {len(author_counts)}")
    print(f"Post-1900 poems: {post_1900} ({(post_1900 / total * 100) if total else 0:.1f}%)")
    print("By era:")
    for e in ERA_DIRS:
        print(f"  {e}: {era_counts[e]}")
    print("Top genders:", dict(gender_counts))
    print(f"Unique origins: {len(origin_counts)}, Unique languages: {len(lang_counts)}")
    print("Top 10 authors:", author_counts.most_common(10))

    if errors:
        print(f"\nERRORS ({len(errors)}):")
        for err in errors[:50]:
            print(" -", err)
        if len(errors) > 50:
            print(f" ... and {len(errors) - 50} more")
        return 1

    print("\nVALIDATION PASSED")
    return 0


if __name__ == "__main__":
    strict = "--strict" in sys.argv
    raise SystemExit(validate(strict_total=strict))
