# Global Lyric Poetry Anthology (1000 BCE – Present)

A curated Markdown anthology of **1,445 lyric poems and substantial long-poem, saga, and verse-drama excerpts** spanning ~1000 BCE to the 21st century, saved individually by era and poet and compiled into [`ANTHOLOGY.md`](ANTHOLOGY.md), alongside an interactive web explorer and memorization games in [`site/index.html`](site/index.html).

## Anthology Highlights

- **Total Entries:** 1,445 (each ≤ 20 verse lines; up to 22 allowed so a complete short poem need not be cut)
- **Unique Poets:** 387 (≤ 20 poems per poet for major canonical figures; expanded allowance up to 35 for William Shakespeare's sonnets and dramatic speeches/songs)
- **Post-1900 Representation:** 524 entries (**36.3%**), including substantial stanzas and excerpts from major 20th- and 21st-century long poems and verse plays
- **Global Breadth:** 42 original languages (English or credited English translations) and 143 cultural/regional origins
- **Biographies:** Short verified poet biographies in every individual poem file, in the compiled Biographical Index of [`ANTHOLOGY.md`](ANTHOLOGY.md), and in the web Poet Directory

## Editorial Rules

1. **Length limit:** Every entry contains at most **20 verse lines**, with an allowance up to 22 so that a complete short poem (such as "The Second Coming") need not be cut. Where cutting would lose something essential (a refrain, a closing line, the turn of an argument), an entry may run to 28 lines if its front matter gives the reason in `line_limit_exception`.
2. **Author cap:** No more than **20 poems** per poet, reserved only for major canonical figures (with an explicit allowance up to 35 for William Shakespeare's dramatic speeches/songs alongside his sonnets).
3. **Short-form sets:** Sets of ~3 haiku, tanka, sijo, epigrams, or ancient fragments may count as a single entry (still ≤ 20 verse lines).
4. **Language:** English poems or credited English translations of global works.
5. **Copyright & fair use:** Pre-1931 publications and verified public-domain/open-license poems appear in full (including full 12–20 line stanzas/sections of longer works); post-1930 copyrighted works (and post-1930 translations) appear strictly as brief, clearly safe fair-use excerpts (≤ 16 lines from larger works) with editorial context.

## Directory Structure

```text
poems/
├── 01_ancient_and_classical/     # c. 1000 BCE – 500 CE (127 poems)
├── 02_medieval_global/           # 500 – 1500 CE (154 poems)
├── 03_early_modern/              # 1500 – 1700 CE (170 poems)
├── 04_eighteenth_century/        # 1700 – 1800 CE (119 poems)
├── 05_nineteenth_century/        # 1800 – 1900 CE (351 poems)
├── 06_early_twentieth_century/   # 1901 – 1930 CE (401 poems)
└── 07_mid_to_contemporary/       # 1931 – Present (123 poems)
site/
├── index.html                    # Interactive explorer + Memorize & Play games
├── styles.css
├── app.js
├── games.js
└── data/
    ├── anthology.json
    └── anthology.js
```

## Scripts & Web Front End

- `python scripts/validate.py --strict` — Validates all 1,445 files, line counts, author caps, metadata, bios, and uniqueness.
- `python scripts/compile.py` — Compiles all individual poem files and `authors.json` into [`ANTHOLOGY.md`](ANTHOLOGY.md).
- `python scripts/build_site.py` — Regenerates `site/data/anthology.json` and `site/data/anthology.js` for the web explorer.
- **Explore & Play in browser:** Open [`site/index.html`](site/index.html) directly or serve the `site/` directory locally with `python -m http.server 8000 -d site`.
