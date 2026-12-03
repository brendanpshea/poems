"""Ingest substantial 12-20 line poems and stanzas from pre-1931 US Public Domain works on Wikisource."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import write_poem_file
from ws_extract import extract_poem_blocks


def strip_line_nums(lines: list[str]) -> list[str]:
    out = []
    for ln in lines:
        s = re.sub(r"\s+\d+$", "", ln).strip()
        out.append(s)
    return out


def split_stanzas(lines: list[str]) -> list[list[str]]:
    stanzas: list[list[str]] = []
    cur: list[str] = []
    for ln in lines:
        if not ln.strip():
            if cur:
                stanzas.append(cur)
                cur = []
        else:
            cur.append(ln.strip())
    if cur:
        stanzas.append(cur)
    return stanzas


def run() -> None:
    # 1. T. S. Eliot (The Waste Land & Prufrock)
    eliot_bio = (
        "St. Louis–born modernist poet, critic, and 1948 Nobel laureate whose early urban miniatures "
        "and The Waste Land reshaped twentieth-century English verse."
    )
    wl = extract_poem_blocks("The Waste Land (Eliot, 1922)")
    wl_b1 = strip_line_nums(wl[1])
    wl_b2 = strip_line_nums(wl[2])
    wl_b3 = strip_line_nums(wl[3])
    wl_b4 = strip_line_nums(wl[4])
    wl_b5 = strip_line_nums(wl[5])

    eliot_entries = [
        (
            "The Waste Land — I. \"April is the cruellest month\"",
            "1922",
            "Public Domain (Wikisource / The Waste Land, 1922)",
            wl_b1[:18],
            True,
            "Opening 18 lines of Part I ('The Burial of the Dead') of Eliot's 433-line modernist landmark (1922).",
        ),
        (
            "The Waste Land — I. \"Unreal City\"",
            "1922",
            "Public Domain (Wikisource / The Waste Land, 1922)",
            wl_b1[59:76],
            True,
            "Closing 17 lines of Part I ('The Burial of the Dead') from Eliot's The Waste Land (1922).",
        ),
        (
            "The Waste Land — II. A Game of Chess (Opening)",
            "1922",
            "Public Domain (Wikisource / The Waste Land, 1922)",
            wl_b2[:17],
            True,
            "Opening 17 lines of Part II ('A Game of Chess') from Eliot's The Waste Land (1922).",
        ),
        (
            "The Waste Land — III. \"By the waters of Leman\"",
            "1922",
            "Public Domain (Wikisource / The Waste Land, 1922)",
            wl_b3[:14],
            True,
            "Opening 14 lines of Part III ('The Fire Sermon') from Eliot's The Waste Land (1922).",
        ),
        (
            "The Waste Land — IV. Death by Water",
            "1922",
            "Public Domain (Wikisource / The Waste Land, 1922)",
            wl_b4,
            True,
            "Complete Part IV (10 lines) of Eliot's The Waste Land (1922).",
        ),
        (
            "The Waste Land — V. \"I sat upon the shore\"",
            "1922",
            "Public Domain (Wikisource / The Waste Land, 1922)",
            [l for l in wl_b5[-16:] if l or True],
            True,
            "Closing passage of Part V ('What the Thunder Said') concluding Eliot's The Waste Land (1922).",
        ),
    ]
    pr = extract_poem_blocks("Prufrock and Other Observations/The Love Song of J. Alfred Prufrock")[0]
    prufrock_open = [l for l in pr[9:23] if l.strip()]
    prufrock_close = pr[-16:]
    eliot_entries.append((
        "The Love Song of J. Alfred Prufrock (Opening)",
        "1915 (book 1917)",
        "Public Domain (Wikisource / Prufrock and Other Observations, 1917)",
        prufrock_open,
        True,
        "Opening 13 lines of Eliot's 131-line dramatic monologue following the Dante epigraph.",
    ))
    eliot_entries.append((
        "The Love Song of J. Alfred Prufrock (Closing)",
        "1915 (book 1917)",
        "Public Domain (Wikisource / Prufrock and Other Observations, 1917)",
        prufrock_close,
        True,
        "Final 13 lines ('I grow old . . . I grow old . . .') concluding Eliot's 1915 dramatic monologue.",
    ))
    for title, dt, src, lines, is_ex, ed in eliot_entries:
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=title,
            author="T. S. Eliot",
            author_dates="1888–1965",
            date=dt,
            origin="United States / United Kingdom",
            tradition="Anglo-American Modernism",
            gender="Male",
            original_language="English",
            translator="",
            source=src,
            copyright_status="public_domain",
            lines=lines,
            bio=eliot_bio,
            is_excerpt=is_ex,
            editorial_note=ed,
        )

    # 2. Wallace Stevens (Sunday Morning, Peter Quince, Le Monocle de Mon Oncle)
    stevens_bio = (
        "Pulitzer Prize–winning American modernist poet and insurance executive whose Harmonium "
        "explores imagination, perception, and reality."
    )
    sm_stanzas = split_stanzas(extract_poem_blocks("Harmonium (Stevens)/Sunday Morning")[0])
    # Each stanza begins with Roman numeral line ("I", "II", ...); strip numeral
    for idx, label in [(0, "I"), (3, "IV"), (6, "VII"), (7, "VIII")]:
        st = [l for l in sm_stanzas[idx] if l != label]
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=f"Sunday Morning — Stanza {label}",
            author="Wallace Stevens",
            author_dates="1879–1955",
            date="1915 (book 1923)",
            origin="United States",
            tradition="American Modernist",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Harmonium, 1923)",
            copyright_status="public_domain",
            lines=st,
            bio=stevens_bio,
            is_excerpt=True,
            editorial_note=f"Complete Stanza {label} (15 lines) from Stevens's eight-stanza blank-verse masterpiece 'Sunday Morning' (1915/1923).",
        )

    pq_lines = extract_poem_blocks("Harmonium (Stevens)/Peter Quince at the Clavier")[0]
    # Part I is lines 0..19 (four 3-line stanzas? actually 5 tercets = 15 lines); Part IV is final ~19 lines
    pq_stanzas = split_stanzas(pq_lines)
    pq_part1 = []
    for st in pq_stanzas[:5]:
        if pq_part1:
            pq_part1.append("")
        pq_part1.extend(st)
    pq_part4 = []
    for st in pq_stanzas[-5:]:
        if pq_part4:
            pq_part4.append("")
        pq_part4.extend(st)
    for part_name, lines, note in [
        ("Peter Quince at the Clavier — I", pq_part1, "Complete Part I (15 lines) of Stevens's musical four-part poem (1915/1923)."),
        ("Peter Quince at the Clavier — IV (Closing)", pq_part4, "Final five tercets (15 lines) of Part IV concluding 'Peter Quince at the Clavier' (1915/1923)."),
    ]:
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=part_name,
            author="Wallace Stevens",
            author_dates="1879–1955",
            date="1915 (book 1923)",
            origin="United States",
            tradition="American Modernist",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Harmonium, 1923)",
            copyright_status="public_domain",
            lines=lines,
            bio=stevens_bio,
            is_excerpt=True,
            editorial_note=note,
        )

    mo_stanzas = split_stanzas(extract_poem_blocks("Harmonium (Stevens)/Le Monocle de Mon Oncle")[0])
    for idx, label in [(0, "I"), (11, "XII")]:
        st = [l for l in mo_stanzas[idx] if l != label]
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=f"Le Monocle de Mon Oncle — Stanza {label}",
            author="Wallace Stevens",
            author_dates="1879–1955",
            date="1918 (book 1923)",
            origin="United States",
            tradition="American Modernist",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Harmonium, 1923)",
            copyright_status="public_domain",
            lines=st,
            bio=stevens_bio,
            is_excerpt=True,
            editorial_note=f"Complete Stanza {label} (11 lines) from Stevens's twelve-stanza meditation on aging and desire (1918/1923).",
        )

    # 3. Ezra Pound (Hugh Selwyn Mauberley + Cathay)
    pound_bio = (
        "Expatriate American poet and critic who spearheaded Imagism and Vorticism, transforming "
        "modern free verse and poetic translation."
    )
    hm_lines = extract_poem_blocks("Hugh Selwyn Mauberley")[1]
    # Restore dropcap F on "OR three years"
    hm_part1 = []
    for ln in hm_lines[1:26]:
        if ln.startswith("OR three years"):
            ln = "For three years" + ln[len("OR three years"):]
        hm_part1.append(ln)
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="Hugh Selwyn Mauberley — I. E. P. Ode pour l'élection de son sépulcre",
        author="Ezra Pound",
        author_dates="1885–1972",
        date="1920",
        origin="United States / Europe",
        tradition="Modernism / Imagism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Hugh Selwyn Mauberley, 1920)",
        copyright_status="public_domain",
        lines=hm_part1,
        bio=pound_bio,
        is_excerpt=True,
        editorial_note="Complete Part I (20 lines) of Pound's landmark 1920 sequence diagnosing postwar literary culture.",
    )
    # Envoi (1919) first 19 lines
    env_idx = next(i for i, l in enumerate(hm_lines) if "ENVOI" in l.upper())
    env_slice = hm_lines[env_idx + 2 : env_idx + 25]
    # Trim to <= 20 non-blank lines
    env_out = []
    vc = 0
    for ln in env_slice:
        if ln.strip():
            vc += 1
        if vc > 18:
            break
        env_out.append(ln)
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="Hugh Selwyn Mauberley — Envoi (1919) (Excerpt)",
        author="Ezra Pound",
        author_dates="1885–1972",
        date="1920",
        origin="United States / Europe",
        tradition="Modernism / Imagism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Hugh Selwyn Mauberley, 1920)",
        copyright_status="public_domain",
        lines=env_out,
        bio=pound_bio,
        is_excerpt=True,
        editorial_note="Opening 18 lines of 'Envoi (1919)' concluding Part I of Hugh Selwyn Mauberley (1920).",
    )
    for cathay_page, title, max_l, note in [
        ("Lustra/The River-Merchant's Wife: A Letter", "The River-Merchant's Wife: A Letter (after Li Bai — Excerpt)", 18, "Opening 18 lines of Pound's famous 1915 Cathay adaptation of Li Bai."),
        ("Lustra/Lament of the Frontier Guard", "Lament of the Frontier Guard (after Li Bai — Excerpt)", 16, "Opening 16 lines from Pound's 1915 Cathay translation of Li Bai."),
    ]:
        blks = extract_poem_blocks(cathay_page)
        if blks:
            raw = blks[0]
            out_l, cnt = [], 0
            for ln in raw:
                if ln.strip():
                    cnt += 1
                if cnt > max_l:
                    break
                out_l.append(ln)
            write_poem_file(
                era_dir="06_early_twentieth_century",
                title=title,
                author="Ezra Pound",
                author_dates="1885–1972",
                date="1915",
                origin="United States / Europe",
                tradition="Modernism / Imagism",
                gender="Male",
                original_language="English",
                translator="",
                source="Public Domain (Wikisource / Cathay in Lustra, 1916)",
                copyright_status="public_domain",
                lines=out_l,
                bio=pound_bio,
                is_excerpt=True,
                editorial_note=note,
            )

    # 4. Wilfred Owen (+6)
    owen_bio = (
        "English soldier-poet whose searing, pararhymed testimony on World War I trench warfare "
        "reshaped modern war poetry."
    )
    owen_pages = [
        ("Poems by Wilfred Owen/Anthem for Doomed Youth", "Anthem for Doomed Youth", 20, False, ""),
        ("Poems by Wilfred Owen/Futility", "Futility", 20, False, ""),
        ("Poems by Wilfred Owen/Arms and the Boy", "Arms and the Boy", 20, False, ""),
        ("Poems by Wilfred Owen/Dulce et Decorum est", "Dulce et Decorum est (Opening)", 16, True, "Opening 16 lines of Owen's 28-line World War I anti-war poem (published posthumously in 1920)."),
        ("Poems by Wilfred Owen/Strange Meeting", "Strange Meeting (Opening)", 18, True, "Opening 18 lines of Owen's 44-line vision of two fallen soldiers meeting in the underworld (1920)."),
        ("Poems by Wilfred Owen/Exposure", "Exposure (Opening Stanzas)", 15, True, "Opening three stanzas (15 of 40 lines) of Owen's harrowing winter-trench lyric (1920)."),
    ]
    for page, title, cap, is_ex, note in owen_pages:
        blks = extract_poem_blocks(page)
        if not blks:
            continue
        out_l, cnt = [], 0
        for ln in blks[0]:
            if ln.strip():
                cnt += 1
            if cnt > cap:
                break
            out_l.append(ln)
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=title,
            author="Wilfred Owen",
            author_dates="1893–1918",
            date="1917–1918 (pub. 1920)",
            origin="England",
            tradition="World War I Trench Poetry",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Poems by Wilfred Owen, 1920)",
            copyright_status="public_domain",
            lines=out_l,
            bio=owen_bio,
            is_excerpt=is_ex,
            editorial_note=note,
        )

    # 5. Siegfried Sassoon (+5)
    sassoon_bio = (
        "English poet, memoirist, and decorated World War I officer celebrated for biting satirical "
        "lyrics condemning trench warfare and military complacency."
    )
    for page, title in [
        ("Counter-Attack and Other Poems/Attack", "Attack"),
        ("Counter-Attack and Other Poems/Base Details", "Base Details"),
        ("Counter-Attack and Other Poems/Does it Matter?", "Does it Matter?"),
        ("Counter-Attack and Other Poems/Dreamers", "Dreamers"),
        ("Counter-Attack and Other Poems/The Rear-guard", "The Rear-Guard (Opening)"),
    ]:
        blks = extract_poem_blocks(page)
        if not blks:
            continue
        out_l, cnt = [], 0
        for ln in blks[0]:
            if ln.strip():
                cnt += 1
            if cnt > 18:
                break
            out_l.append(ln)
        is_ex = "Opening" in title
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=title,
            author="Siegfried Sassoon",
            author_dates="1886–1967",
            date="1918",
            origin="England",
            tradition="World War I Trench Poetry",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Counter-Attack and Other Poems, 1918)",
            copyright_status="public_domain",
            lines=out_l,
            bio=sassoon_bio,
            is_excerpt=is_ex,
            editorial_note="Opening 18 lines of Sassoon's tunnel-combat poem from Counter-Attack (1918)." if is_ex else "",
        )

    # 6. Jean Toomer (+6 from Cane, 1923)
    toomer_bio = (
        "American poet and novelist whose genre-blending Harlem Renaissance masterwork Cane (1923) "
        "fuses Southern Black folk song with modernist lyric."
    )
    for page, title, cap, is_ex, note in [
        ("Cane (Toomer)/Reapers", "Reapers", 20, False, ""),
        ("Cane (Toomer)/November Cotton Flower", "November Cotton Flower", 20, False, ""),
        ("Cane (Toomer)/Face", "Face", 20, False, ""),
        ("Cane (Toomer)/Beehive", "Beehive", 20, False, ""),
        ("Cane (Toomer)/Cotton Song", "Cotton Song", 20, False, ""),
        ("Cane (Toomer)/Song of the Son", "Song of the Son (Opening)", 18, True, "Opening 18 lines of Toomer's 23-line lyric from Cane (1923)."),
    ]:
        blks = extract_poem_blocks(page)
        if not blks:
            continue
        out_l, cnt = [], 0
        for ln in blks[0]:
            if ln.strip():
                cnt += 1
            if cnt > cap:
                break
            out_l.append(ln)
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=title,
            author="Jean Toomer",
            author_dates="1894–1967",
            date="1923",
            origin="United States",
            tradition="Harlem Renaissance / Modernism",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Cane, 1923)",
            copyright_status="public_domain",
            lines=out_l,
            bio=toomer_bio,
            is_excerpt=is_ex,
            editorial_note=note,
        )

    # 7. Countee Cullen Heritage (opening 19 lines)
    her_lines = extract_poem_blocks("Color (Cullen)/Heritage")[0][:20]
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="Heritage (Opening)",
        author="Countee Cullen",
        author_dates="1903–1946",
        date="1925",
        origin="United States",
        tradition="Harlem Renaissance",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Color, 1925)",
        copyright_status="public_domain",
        lines=her_lines,
        bio="Leading Harlem Renaissance poet known for classical sonnet and quatrain forms examining Black identity, faith, and heritage.",
        is_excerpt=True,
        editorial_note="Opening 19 lines of Cullen's 128-line meditation on African heritage from Color (1925).",
    )

    # 8. Edna St. Vincent Millay — Renascence (opening 18 lines) + The Shroud
    millay_bio = (
        "Pulitzer Prize–winning American lyric poet and playwright celebrated for witty, rebellious "
        "Jazz Age verse and masterful sonnets."
    )
    ren_lines = extract_poem_blocks("Renascence and Other Poems/Renascence")[0][:18]
    if ren_lines:
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title="Renascence (Opening)",
            author="Edna St. Vincent Millay",
            author_dates="1892–1950",
            date="1912 (book 1917)",
            origin="United States",
            tradition="American Lyric / Modernist",
            gender="Female",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Renascence and Other Poems, 1917)",
            copyright_status="public_domain",
            lines=ren_lines,
            bio=millay_bio,
            is_excerpt=True,
            editorial_note="Opening 18 lines of Millay's breakthrough 214-line visionary poem written at age nineteen.",
        )
    shr_blks = extract_poem_blocks("Renascence and Other Poems/The Shroud")
    if shr_blks:
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title="The Shroud",
            author="Edna St. Vincent Millay",
            author_dates="1892–1950",
            date="1917",
            origin="United States",
            tradition="American Lyric / Modernist",
            gender="Female",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Renascence and Other Poems, 1917)",
            copyright_status="public_domain",
            lines=shr_blks[0],
            bio=millay_bio,
        )


if __name__ == "__main__":
    run()
