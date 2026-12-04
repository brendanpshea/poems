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


MODERN_SUFFIX = ".modern.md"
MODERN_PUBLISHED = {"approved", "revised"}
MODERN_STATUSES = MODERN_PUBLISHED | {"sourced", "translated", "needs_revision", "needs_human", "held"}
MODERN_REQUIRED = {
    "translation_of",
    "title",
    "author",
    "original_language",
    "translator",
    "original_source",
    "verse_lines",
    "status",
}


LINE_TARGET = 20
LINE_LIMIT = 22  # allowed without comment, so a complete short poem need not be cut
LINE_LIMIT_WITH_REASON = 28  # allowed only with a stated reason in the front matter


def line_limit_error(meta: dict, n: int) -> str | None:
    """Entries aim for 20 lines and may run to 22. A file may go a little further, up to 28,
    when cutting it would lose something essential (a refrain, a closing line, the turn of an
    argument), by giving the reason in ``line_limit_exception: "<why>"``."""
    reason = str(meta.get("line_limit_exception") or "").strip()
    if n <= LINE_LIMIT:
        if reason:
            return f"line_limit_exception is set but the poem has only {n} lines; remove it"
        return None
    if not reason:
        return (
            f"{n} verse lines exceeds limit of {LINE_LIMIT} (target is {LINE_TARGET}); "
            f'up to {LINE_LIMIT_WITH_REASON} is allowed with line_limit_exception: "<reason>"'
        )
    if n > LINE_LIMIT_WITH_REASON:
        return f"{n} verse lines exceeds even the excepted limit of {LINE_LIMIT_WITH_REASON}"
    return None


def is_modern(path: Path) -> bool:
    """True for a modern-translation sibling file (<slug>.modern.md)."""
    return path.name.endswith(MODERN_SUFFIX)


def classic_files(root: Path) -> list[Path]:
    """All classic poem files under root (skips _-prefixed and .modern.md files)."""
    return [
        pf for pf in sorted(root.rglob("*.md")) if not pf.name.startswith("_") and not is_modern(pf)
    ]


def parse_frontmatter(fm_raw: str) -> dict:
    meta: dict = {}
    for line in fm_raw.splitlines():
        if not line.strip() or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if v.startswith('"') and v.endswith('"'):
            v = json.loads(v)
        elif v in ("true", "false"):
            v = v == "true"
        elif re.fullmatch(r"\d+", v):
            v = int(v)
        meta[k] = v
    return meta


def parse_modern_file(path: Path) -> dict:
    """Parse a .modern.md file into {meta, verse, note, original}."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.DOTALL)
    if not m:
        raise ValueError(f"{path}: missing YAML frontmatter")
    meta = parse_frontmatter(m.group(1))
    body = m.group(2)
    parts = re.split(r"\n## Original[^\n]*\n", body, maxsplit=1)
    if len(parts) != 2:
        raise ValueError(f"{path}: missing '## Original' section")
    head = re.sub(r"\n---\s*$", "", parts[0].rstrip())
    original = "\n".join(ln.rstrip() for ln in parts[1].strip().splitlines())
    note = ""
    nm = re.search(r"\*\*Translator's Note:\*\*(.*)$", head, re.DOTALL)
    if nm:
        note = " ".join(nm.group(1).split())
        head = head[: nm.start()]
    lines = head.strip().splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    verse = "\n".join(ln.rstrip() for ln in lines).strip()
    return {"meta": meta, "verse": verse, "note": note, "original": original}


def modern_for(classic_path: Path) -> dict | None:
    """Return the parsed, published modern translation for a classic file, if any."""
    mp = classic_path.with_name(classic_path.stem + MODERN_SUFFIX)
    if not mp.exists():
        return None
    parsed = parse_modern_file(mp)
    if parsed["meta"].get("status") not in MODERN_PUBLISHED:
        return None
    return parsed


def validate_modern_files(errors: list[str]) -> Counter:
    statuses: Counter[str] = Counter()
    for mp in sorted(POEMS_DIR.rglob("*" + MODERN_SUFFIX)):
        try:
            parsed = parse_modern_file(mp)
        except Exception as exc:
            errors.append(str(exc))
            continue
        meta = parsed["meta"]
        missing = MODERN_REQUIRED - set(meta.keys())
        if missing:
            errors.append(f"{mp}: missing frontmatter keys {sorted(missing)}")
            continue
        status = meta["status"]
        statuses[status] += 1
        if status not in MODERN_STATUSES:
            errors.append(f"{mp}: unknown status '{status}'")
        classic = mp.with_name(str(meta["translation_of"]))
        if meta.get("modern_only") and not classic.exists():
            # New entry with no older translation: its classic-format file is generated
            # from this file by scripts/make_modern_only.py once the translation is approved.
            if status in MODERN_PUBLISHED:
                errors.append(f"{mp}: run scripts/make_modern_only.py to generate its entry file")
        elif not classic.exists() or classic.name != mp.name[: -len(MODERN_SUFFIX)] + ".md":
            errors.append(f"{mp}: translation_of does not name its sibling classic file")
        else:
            cmeta, _, _ = parse_poem_file(classic)
            if cmeta.get("author") != meta["author"]:
                errors.append(f"{mp}: author differs from classic file")
            if cmeta.get("original_language", "English") == "English":
                errors.append(f"{mp}: classic file is not a translation")
        if not parsed["original"]:
            errors.append(f"{mp}: empty Original section")
        if status in MODERN_PUBLISHED:
            n = count_verse_lines(parsed["verse"])
            if "PENDING" in parsed["verse"] or n == 0:
                errors.append(f"{mp}: published but has no translation")
            err = line_limit_error(meta, n)
            if err:
                errors.append(f"{mp}: {err}")
            if meta["verse_lines"] != n:
                errors.append(f"{mp}: frontmatter verse_lines={meta['verse_lines']} != actual={n}")
            if not parsed["note"] or parsed["note"] == "PENDING":
                errors.append(f"{mp}: missing Translator's Note")
    return statuses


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

    poem_files = classic_files(POEMS_DIR)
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
        err = line_limit_error(meta, actual_lines)
        if err:
            errors.append(f"{pf}: {err}")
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

    modern_statuses = validate_modern_files(errors)

    total = sum(author_counts.values())
    post_1900 = era_counts["06_early_twentieth_century"] + era_counts["07_mid_to_contemporary"]

    if strict_total and total != 1445:
        errors.append(f"Total poems is {total}, expected 1445")

    print(f"Total poems: {total}")
    print(f"Unique authors: {len(author_counts)}")
    print(f"Post-1900 poems: {post_1900} ({(post_1900 / total * 100) if total else 0:.1f}%)")
    print("By era:")
    for e in ERA_DIRS:
        print(f"  {e}: {era_counts[e]}")
    print("Top genders:", dict(gender_counts))
    print(f"Unique origins: {len(origin_counts)}, Unique languages: {len(lang_counts)}")
    print("Top 10 authors:", author_counts.most_common(10))
    print("Modern translations by status:", dict(modern_statuses))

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
