# Instructions for sourcing a new modern-only entry

You are working in the repository c:\Github\poems, a poetry anthology of short poems and excerpts. Do not run git. Do not modify or delete existing files. Be economical; keep your final answer short.

These new entries are famous non-English poems whose ORIGINAL was first published before 1931 (so it is public domain in the US) but for which only copyrighted English translations exist. The anthology will carry its own new translation, made later by someone else. Your job is only to choose, verify and source: for each poem you write ONE skeleton file holding the entry metadata and the original text.

Rules:
1. Publication date: for every poem, confirm from a reliable source (Wikipedia/Wikisource page for the poem or collection, a library or scholarly page) that the original poem was first published before 1 January 1931, in a book or periodical. Record the year and where it appeared. Posthumously published poems count by their publication year, not the year written. If you cannot confirm a pre-1931 publication, choose a different poem.
2. Text: FETCH the original from a page you actually open this session (the relevant-language Wikisource, Project Gutenberg, Zeno.org, Biblioteca Virtual Miguel de Cervantes, ilibrary.ru / rvb.ru / culture.ru for Russian, or another reliable site). Use WebFetch/WebSearch, or curl with a generic User-Agent and no personal details. Never write the original from memory; you may use your knowledge to recognise the poem and to check the fetched text.
3. Length: at most 20 verse lines (22 allowed if that completes a poem). If a poem or passage of 23-28 lines would lose something essential by being cut (a refrain, the famous closing line, the turn of an argument), give it whole and add the front-matter line `line_limit_exception: "<one-sentence reason>"`; do not use this merely to fit more in. Give whole poems where they fit; otherwise one continuous passage of whole stanzas (is_excerpt: true) chosen to include the poem's most famous lines.
4. Skip any poem already in the anthology (grep poems/ for the poet's name first; if the poet already has a directory, use it and reuse the author metadata from an existing file exactly).
5. File location: poems/<era_dir>/<author-slug>/<poem-slug>.modern.md where era_dir is 05_nineteenth_century for works dated 1800-1900 and 06_early_twentieth_century for 1901-1930; slugs are lowercase ASCII with hyphens (e.g. pablo-neruda/poem-20-tonight-i-can-write.modern.md).
6. File format, EXACTLY (all string values in double quotes on one line; do not put double quotes inside a value, use single quotes instead):

---
translation_of: "<poem-slug>.md"
modern_only: true
title: "<provisional English title>"
original_title: "<title in the original language and script>"
author: "<poet's name as usually given in English>"
author_dates: "<e.g. 1904–1973>"
date: "<year of first publication>"
origin: "<country, e.g. Chile>"
tradition: "<e.g. Latin American Modernism>"
gender: "<Male|Female>"
bio: "<one factual sentence about the poet>"
editorial_note: "<one sentence: the collection and year it comes from, and if an excerpt, which part>"
original_language: "<e.g. Spanish>"
translator: "Claude (Anthropic), AI translation, 2026"
original_source: "<URL fetched> (<site/edition>)"
is_excerpt: <true|false>
verse_lines: 0
status: "sourced"
---

# <provisional English title>

TRANSLATION PENDING

**Translator's Note:** PENDING

---

## Original

<the original text, one verse line per line, blank line between stanzas>

7. Finish by running: python scripts/validate.py (not --strict; ignore a "Total poems" message and errors in files you did not create) and fix any errors in your files.

Return: the list of files written WITHOUT the .modern.md extension, one per line, each followed by: first publication (venue, year) and the URL confirming it. Then list anything you had to drop and why.
