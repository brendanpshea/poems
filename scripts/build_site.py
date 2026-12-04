"""Build static JSON/JS dataset for the interactive web front end from individual poem files."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compile import ERA_TITLES
from validate import ERA_DIRS, classic_files, count_verse_lines, modern_for, parse_poem_file

ROOT = Path(__file__).resolve().parent.parent
POEMS_DIR = ROOT / "poems"
AUTHORS_FILE = ROOT / "authors.json"
SITE_DATA_DIR = ROOT / "site" / "data"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


THEMES_PATH = ROOT / "themes.json"
THEMES = json.loads(THEMES_PATH.read_text(encoding="utf-8")) if THEMES_PATH.exists() else {}
THEMES_USED: set[str] = set()


def themes_for(poem: dict) -> list[str]:
    """Themes (from themes.json) that list this poem's author or its file."""
    stem = poem["file"][: -len(".md")]
    found = []
    for key, spec in THEMES.items():
        if poem["author"] in spec.get("authors", []):
            THEMES_USED.add(f"{key}:author:{poem['author']}")
            found.append(key)
        elif stem in spec.get("files", []):
            THEMES_USED.add(f"{key}:file:{stem}")
            found.append(key)
    return found


def unused_theme_entries() -> list[str]:
    out = []
    for key, spec in THEMES.items():
        out += [f"{key}: author {a}" for a in spec.get("authors", []) if f"{key}:author:{a}" not in THEMES_USED]
        out += [f"{key}: file {f}" for f in spec.get("files", []) if f"{key}:file:{f}" not in THEMES_USED]
    return out


def build_site_data() -> None:
    authors_db = json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
    poems: list[dict] = []
    idx = 0

    for era in ERA_DIRS:
        edir = POEMS_DIR / era
        if not edir.exists():
            continue
        files = classic_files(edir)
        # Sort consistently by author then title
        parsed_list = []
        for pf in files:
            if pf.name.startswith("_"):
                continue
            meta, verse_text, _ = parse_poem_file(pf)
            raw_text = pf.read_text(encoding="utf-8")
            ed_match = re.search(r"(\*\*Editorial Note:\*\*.*?)(?:\n---|\Z)", raw_text, re.DOTALL)
            ed_note = ed_match.group(1).replace("**Editorial Note:**", "").strip() if ed_match else ""
            # Clean trailing two-space markdown line breaks for clean display
            clean_verse = "\n".join(ln.rstrip() for ln in verse_text.splitlines())
            modern = modern_for(pf)
            if modern:
                mm = modern["meta"]
                modern = {
                    "title": mm["title"],
                    "original_title": mm.get("original_title", ""),
                    "translator": mm["translator"],
                    "original_source": mm["original_source"],
                    "verse_lines": int(mm["verse_lines"]),
                    "verse": modern["verse"],
                    "note": modern["note"],
                    "original": modern["original"],
                }
            parsed_list.append((pf, meta, clean_verse, ed_note, modern))

        parsed_list.sort(key=lambda item: (item[1]["author"].lower(), item[1]["title"].lower()))
        for pf, meta, clean_verse, ed_note, modern in parsed_list:
            idx += 1
            poems.append(
                {
                    "id": idx,
                    "slug": f"{idx:04d}-{slugify(meta['author'])}-{slugify(meta['title'])}",
                    "era_dir": era,
                    "era_title": ERA_TITLES[era],
                    "title": meta["title"],
                    "author": meta["author"],
                    "author_dates": meta["author_dates"],
                    "date": meta["date"],
                    "origin": meta["origin"],
                    "tradition": meta.get("tradition", ""),
                    "gender": meta.get("gender", "Unknown"),
                    "original_language": meta.get("original_language", "English"),
                    "translator": meta.get("translator", ""),
                    "source": meta["source"],
                    "copyright_status": meta["copyright_status"],
                    "is_collection": bool(meta.get("is_collection", False)),
                    "is_excerpt": bool(meta.get("is_excerpt", False)),
                    "verse_lines": int(meta["verse_lines"]),
                    "verse": clean_verse,
                    "editorial_note": ed_note,
                    "file": str(pf.relative_to(ROOT)).replace("\\", "/"),
                }
            )
            if modern:
                poems[-1]["modern"] = modern
            if meta.get("modern_only"):
                poems[-1]["modern_only"] = True
            themes = themes_for(poems[-1])
            if themes:
                poems[-1]["themes"] = themes

    payload = {
        "meta": {
            "title": "A Global Anthology of 1,445 Lyric Poems (1000 BCE – Present)",
            "total_poems": len(poems),
            "total_authors": len(authors_db),
            "eras": [{"id": e, "title": ERA_TITLES[e]} for e in ERA_DIRS],
            "themes": [{"id": k, "label": v.get("label", k)} for k, v in THEMES.items()],
        },
        "authors": authors_db,
        "poems": poems,
    }

    SITE_DATA_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(payload, ensure_ascii=False)
    (SITE_DATA_DIR / "anthology.json").write_text(json_str, encoding="utf-8")
    (SITE_DATA_DIR / "anthology.js").write_text(
        "window.ANTHOLOGY_DATA = " + json_str + ";\n", encoding="utf-8"
    )
    print(f"Modern translations included: {sum(1 for p in poems if 'modern' in p)}")
    for key in THEMES:
        print(f"Theme {key}: {sum(1 for p in poems if key in p.get('themes', []))} poems")
    for entry in unused_theme_entries():
        print(f"WARNING: themes.json entry matches no poem -> {entry}")
    print(f"Built site data: {len(poems)} poems, {len(authors_db)} authors -> {SITE_DATA_DIR}")


if __name__ == "__main__":
    build_site_data()
