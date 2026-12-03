"""Ingest 89 verified entries (famous pre-1900 near-misses + post-1900 gems) to reach 1,200 total."""

from __future__ import annotations

import re
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import POEMS_DIR, fetch_json, write_poem_file
from validate import parse_poem_file
from ws_extract import extract_poem_blocks


def load_existing() -> tuple[Counter[str], set[tuple[str, str]], set[str], int]:
    ac: Counter[str] = Counter()
    pairs: set[tuple[str, str]] = set()
    texts: set[str] = set()
    total = 0
    for pf in POEMS_DIR.rglob("*.md"):
        if pf.name.startswith("_"):
            continue
        meta, verse, _ = parse_poem_file(pf)
        ac[meta["author"]] += 1
        pairs.add((meta["author"].lower(), re.sub(r"\W+", "", meta["title"].lower())))
        texts.add(re.sub(r"\s+", " ", verse.lower()).strip())
        total += 1
    return ac, pairs, texts, total


def take_verse_lines(lines: list[str], max_lines: int) -> list[str]:
    out: list[str] = []
    cnt = 0
    for ln in lines:
        if ln.strip():
            cnt += 1
        if cnt > max_lines:
            break
        out.append(ln)
    while out and not out[-1].strip():
        out.pop()
    return out


def fetch_pdb(author: str, title: str) -> list[str]:
    url = "https://poetrydb.org/author,title/" + urllib.parse.quote(author) + ";" + urllib.parse.quote(title)
    res = fetch_json(url, min_delay=0.05)
    if isinstance(res, list) and res:
        return res[0].get("lines", [])
    return []


def split_stanzas(lines: list[str]) -> list[list[str]]:
    stanzas: list[list[str]] = []
    cur: list[str] = []
    for ln in lines:
        if not ln.strip():
            if cur:
                stanzas.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        stanzas.append(cur)
    return stanzas


def join_stanzas(stanzas: list[list[str]]) -> list[str]:
    out: list[str] = []
    for s in stanzas:
        if out:
            out.append("")
        out.extend(s)
    return out


def run() -> None:
    ac, pairs, texts, total = load_existing()
    print(f"Starting from {total}; target is 1200 (need {1200 - total}).", flush=True)
    candidates: list[dict] = []

    # 1. Explicitly mentioned Han Dynasty near-misses (Era 01)
    han_bio = (
        "Anonymous folk and literati poets of Han dynasty China whose 'Nineteen Old Poems' "
        "and Music Bureau (Yuefu) ballads shaped classical Chinese lyricism."
    )
    for page, title, orig_len in [
        ("A Hundred and Seventy Chinese Poems/Fighting South of the Castle", "Fighting South of the Castle (Excerpt)", 22),
        ("A Hundred and Seventy Chinese Poems/Song of Snow-white Heads", "Song of Snow-white Heads (Excerpt)", 25),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            raw = [l for l in blks[0] if not l.isupper() or len(l) > 45]
            lines = take_verse_lines(raw, 18)
            candidates.append({
                "era_dir": "01_ancient_and_classical",
                "title": title,
                "author": "Anonymous (Han Dynasty)",
                "author_dates": "c. 2nd c. BCE – 2nd c. CE",
                "date": "c. 1st c. BCE – 2nd c. CE",
                "origin": "Han Dynasty China",
                "tradition": "Chinese Yuefu & Old Poems",
                "gender": "Unknown",
                "original_language": "Classical Chinese",
                "translator": "Arthur Waley (1918)",
                "source": "Public Domain (Wikisource / A Hundred and Seventy Chinese Poems, 1918)",
                "copyright_status": "public_domain",
                "is_excerpt": True,
                "editorial_note": f"Opening 18 lines (of {orig_len}) from Arthur Waley's 1918 translation.",
                "lines": lines,
                "bio": han_bio,
            })

    # 2. Era 03 Early Modern classics (Marvell, Donne, Herbert, Milton, Marlowe, Shakespeare)
    marvell_bio = (
        "English Metaphysical poet, satirist, and Member of Parliament praised for luminous garden "
        "meditations and carpe diem wit."
    )
    coy = extract_poem_blocks("Miscellaneous Poems (Marvell)/To his Coy Mistress")[0]
    candidates.append({
        "era_dir": "03_early_modern",
        "title": "To His Coy Mistress (Opening)",
        "author": "Andrew Marvell",
        "author_dates": "1621–1678",
        "date": "c. 1650 (pub. 1681)",
        "origin": "England",
        "tradition": "English Metaphysical",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Miscellaneous Poems, 1681)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening 20 lines (Part I) of Marvell's 46-line carpe diem masterpiece (1681).",
        "lines": take_verse_lines(coy, 20),
        "bio": marvell_bio,
    })

    donne_bio = (
        "English poet, satirist, and Dean of St Paul's Cathedral, celebrated as the foremost figure "
        "of Metaphysical poetry for his intricate wit and spiritual intensity."
    )
    sun_lines = extract_poem_blocks("Poems of John Donne/Volume 1/The Sun Rising")[0]
    candidates.append({
        "era_dir": "03_early_modern",
        "title": "The Sun Rising (Stanzas I–II)",
        "author": "John Donne",
        "author_dates": "1572–1631",
        "date": "1633",
        "origin": "England",
        "tradition": "English Metaphysical",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Poems of John Donne, 1633)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "First two ten-line stanzas (20 of 30 lines) of Donne's celebrated aubade.",
        "lines": take_verse_lines(sun_lines, 20),
        "bio": donne_bio,
    })
    val_lines = extract_poem_blocks("Poems of John Donne/Volume 1/A Valediction Forbidding Mourning")[0]
    val_stanzas = split_stanzas(val_lines)
    candidates.append({
        "era_dir": "03_early_modern",
        "title": "A Valediction: Forbidding Mourning (Stanzas I & VII–IX)",
        "author": "John Donne",
        "author_dates": "1572–1631",
        "date": "1633",
        "origin": "England",
        "tradition": "English Metaphysical",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Poems of John Donne, 1633)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening stanza plus the famous compass-conceit closing three stanzas (16 of 36 lines).",
        "lines": join_stanzas([val_stanzas[0]] + val_stanzas[-3:]),
        "bio": donne_bio,
    })

    love3 = extract_poem_blocks("The Temple: Sacred Poems and Private Ejaculations/Love (III)")[0]
    candidates.append({
        "era_dir": "03_early_modern",
        "title": "Love (III)",
        "author": "George Herbert",
        "author_dates": "1593–1633",
        "date": "1633",
        "origin": "Wales / England",
        "tradition": "English Metaphysical",
        "gender": "Male",
        "source": "Public Domain (Wikisource / The Temple, 1633)",
        "copyright_status": "public_domain",
        "lines": love3,
        "bio": "Welsh-born English poet, orator, and Anglican priest whose posthumous collection The Temple (1633) exemplifies devotional Metaphysical lyric.",
    })

    son16 = extract_poem_blocks("Poems, &c. Upon Several Occasions/Sonnets/Sonnet 16")[0]
    candidates.append({
        "era_dir": "03_early_modern",
        "title": "Sonnet 19 (\"When I consider how my light is spent\")",
        "author": "John Milton",
        "author_dates": "1608–1674",
        "date": "c. 1652–1655 (pub. 1673)",
        "origin": "England",
        "tradition": "English Seventeenth-Century",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Poems, 1673)",
        "copyright_status": "public_domain",
        "lines": son16,
        "bio": "English poet and polemicist, author of Paradise Lost, whose sonnets transformed the Italian form into an instrument of political and personal meditation.",
    })

    marlowe = fetch_pdb("Christopher Marlowe", "The Passionate Shepherd to His Love")
    if marlowe:
        m_st = split_stanzas(marlowe)
        candidates.append({
            "era_dir": "03_early_modern",
            "title": "The Passionate Shepherd to His Love (Stanzas I–IV)",
            "author": "Christopher Marlowe",
            "author_dates": "1564–1593",
            "date": "1599",
            "origin": "England",
            "tradition": "Elizabethan Pastoral",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / The Passionate Pilgrim, 1599)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Opening four quatrains (16 of 24 lines) of Marlowe's famous Elizabethan pastoral invitation.",
            "lines": join_stanzas(m_st[:4]),
            "bio": "Elizabethan playwright and poet whose 'mighty line' transformed English drama and whose pastoral lyric 'The Passionate Shepherd' sparked generations of replies.",
        })

    # Shakespeare +2 (reaching 20)
    shakespeare_bio = (
        "English playwright, poet, and actor of Stratford-upon-Avon and London, widely regarded "
        "as the preeminent dramatist and sonneteer in the English language."
    )
    son12 = fetch_pdb("William Shakespeare", "Sonnet 12")
    if son12:
        candidates.append({
            "era_dir": "03_early_modern",
            "title": "Sonnet 12: When I do count the clock that tells the time",
            "author": "William Shakespeare",
            "author_dates": "1564–1616",
            "date": "1609",
            "origin": "England",
            "tradition": "English Renaissance",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Sonnets, 1609)",
            "copyright_status": "public_domain",
            "lines": son12,
            "bio": shakespeare_bio,
        })
    son19 = fetch_pdb("William Shakespeare", "Sonnet 19")
    if son19:
        candidates.append({
            "era_dir": "03_early_modern",
            "title": "Sonnet 19: Devouring Time, blunt thou the lion's paws",
            "author": "William Shakespeare",
            "author_dates": "1564–1616",
            "date": "1609",
            "origin": "England",
            "tradition": "English Renaissance",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Sonnets, 1609)",
            "copyright_status": "public_domain",
            "lines": son19,
            "bio": shakespeare_bio,
        })

    # 3. Era 04 Eighteenth Century near-misses (Wheatley, Blake, Burns)
    wheatley_bio = (
        "West African-born American poet enslaved in Boston whose Poems on Various Subjects, "
        "Religious and Moral (1773) made her the first published African American woman poet."
    )
    for page, title, cap, orig in [
        ("Poems on Various Subjects, Religious and Moral/On Virtue", "On Virtue (Excerpt)", 18, 21),
        ("Poems on Various Subjects, Religious and Moral/Ode to Neptune", "Ode to Neptune (Excerpt)", 16, 22),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            candidates.append({
                "era_dir": "04_eighteenth_century",
                "title": title,
                "author": "Phillis Wheatley",
                "author_dates": "c. 1753–1784",
                "date": "1773",
                "origin": "Colonial America / Senegal",
                "tradition": "Early African American / Neoclassical",
                "gender": "Female",
                "source": "Public Domain (Wikisource / Poems on Various Subjects, Religious and Moral, 1773)",
                "copyright_status": "public_domain",
                "is_excerpt": True,
                "editorial_note": f"Opening {cap} lines (of {orig}) from Wheatley's 1773 collection.",
                "lines": take_verse_lines(blks[0], cap),
                "bio": wheatley_bio,
            })

    blake_bio = (
        "English visionary poet, painter, and printmaker whose illuminated Songs of Innocence "
        "and of Experience fuse lyric simplicity with radical prophetic critique."
    )
    tyger = fetch_pdb("William Blake", "The Tyger")
    if tyger:
        t_st = split_stanzas(tyger)
        candidates.append({
            "era_dir": "04_eighteenth_century",
            "title": "The Tyger (Stanzas I, II, V & VI)",
            "author": "William Blake",
            "author_dates": "1757–1827",
            "date": "1794",
            "origin": "England",
            "tradition": "Pre-Romantic Visionary",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Songs of Experience, 1794)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Four iconic quatrains (16 of 24 lines) from Blake's Songs of Experience (1794).",
            "lines": join_stanzas([t_st[0], t_st[1], t_st[4], t_st[5]]),
            "bio": blake_bio,
        })
    aug = extract_poem_blocks("The Pickering Manuscript/Auguries of Innocence")[0]
    candidates.append({
        "era_dir": "04_eighteenth_century",
        "title": "Auguries of Innocence (Opening)",
        "author": "William Blake",
        "author_dates": "1757–1827",
        "date": "c. 1803",
        "origin": "England",
        "tradition": "Pre-Romantic Visionary",
        "gender": "Male",
        "source": "Public Domain (Wikisource / The Pickering Manuscript)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening 16 lines ('To see a World in a Grain of Sand...') of Blake's 132-line prophetic proverb poem.",
        "lines": take_verse_lines(aug, 16),
        "bio": blake_bio,
    })

    burns_bio = (
        "Scotland's national poet, whose Scots and English songs drew on folk melody to celebrate "
        "love, egalitarianism, and rural life."
    )
    red_rose = fetch_pdb("Robert Burns", "A Red, Red Rose")
    if red_rose:
        candidates.append({
            "era_dir": "04_eighteenth_century",
            "title": "A Red, Red Rose",
            "author": "Robert Burns",
            "author_dates": "1759–1796",
            "date": "1794",
            "origin": "Scotland",
            "tradition": "Scottish Lyric & Song",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / 1794)",
            "copyright_status": "public_domain",
            "lines": red_rose,
            "bio": burns_bio,
        })

    # 4. Era 05 Nineteenth Century near-misses & classics
    ww_bio = (
        "Co-founder of English Romanticism with Samuel Taylor Coleridge and Poet Laureate (1843–1850), "
        "celebrated for lyrics of nature, memory, and ordinary life."
    )
    daff = fetch_pdb("William Wordsworth", "I Wandered Lonely as a Cloud")
    if daff:
        d_st = split_stanzas(daff)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "I Wandered Lonely as a Cloud (Stanzas I, II & IV)",
            "author": "William Wordsworth",
            "author_dates": "1770–1850",
            "date": "1807 (rev. 1815)",
            "origin": "England",
            "tradition": "English Romantic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Poems, in Two Volumes, 1807)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Three of four six-line stanzas (18 of 24 lines) from Wordsworth's classic Lake District lyric.",
            "lines": join_stanzas([d_st[0], d_st[1], d_st[3]]),
            "bio": ww_bio,
        })

    keats_bio = (
        "Second-generation English Romantic poet whose odes, sonnets, and letters achieved "
        "extraordinary sensory richness before his death at twenty-five."
    )
    autumn = fetch_pdb("John Keats", "To Autumn")
    if autumn:
        a_st = split_stanzas(autumn)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "To Autumn — Stanza I",
            "author": "John Keats",
            "author_dates": "1795–1821",
            "date": "1819 (pub. 1820)",
            "origin": "England",
            "tradition": "English Romantic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Lamia, Isabella, The Eve of St. Agnes, and Other Poems, 1820)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Complete opening eleven-line stanza (of 33 lines) of Keats's final great ode.",
            "lines": a_st[0],
            "bio": keats_bio,
        })
    urn = fetch_pdb("John Keats", "Ode on a Grecian Urn")
    if urn:
        u_st = split_stanzas(urn)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "Ode on a Grecian Urn (Stanzas I & V)",
            "author": "John Keats",
            "author_dates": "1795–1821",
            "date": "1819 (pub. 1820)",
            "origin": "England",
            "tradition": "English Romantic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / 1820)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Opening and closing stanzas (20 of 50 lines) of Keats's 'Ode on a Grecian Urn' (1819).",
            "lines": join_stanzas([u_st[0], u_st[-1]]),
            "bio": keats_bio,
        })
    night = fetch_pdb("John Keats", "Ode to a Nightingale")
    if night:
        n_st = split_stanzas(night)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "Ode to a Nightingale — Stanza VII",
            "author": "John Keats",
            "author_dates": "1795–1821",
            "date": "1819",
            "origin": "England",
            "tradition": "English Romantic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / 1820)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Complete Stanza VII ('Thou wast not born for death, immortal Bird!', 10 of 80 lines) from Keats's ode.",
            "lines": n_st[6],
            "bio": keats_bio,
        })

    whitman_bio = (
        "American poet, essayist, and journalist whose Leaves of Grass pioneered free verse in "
        "celebration of democracy, the body, and the cosmos."
    )
    cap_blk = extract_poem_blocks("Poems That Every Child Should Know/O Captain! My Captain!")[0]
    cap_st = split_stanzas([l for l in cap_blk if l.strip() != "Walt Whitman."])
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "O Captain! My Captain! (Stanzas I–II)",
        "author": "Walt Whitman",
        "author_dates": "1819–1892",
        "date": "1865",
        "origin": "United States",
        "tradition": "American Transcendentalist / Elegy",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Sequel to Drum-Taps, 1865)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "First two eight-line stanzas (16 of 24 lines) of Whitman's elegy for Abraham Lincoln.",
        "lines": join_stanzas(cap_st[:2]),
        "bio": whitman_bio,
    })
    som = extract_poem_blocks("Poems That Every Child Should Know/Song of Myself")[0]
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "Song of Myself — Section 1",
        "author": "Walt Whitman",
        "author_dates": "1819–1892",
        "date": "1855 (rev. 1881)",
        "origin": "United States",
        "tradition": "American Transcendentalist / Free Verse",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Leaves of Grass)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Complete Section 1 (13 lines) launching Whitman's epic 'Song of Myself' in Leaves of Grass.",
        "lines": take_verse_lines(som, 13),
        "bio": whitman_bio,
    })

    kubla = extract_poem_blocks("Christabel; Kubla Khan; The Pains of Sleep (1816)/Kubla Khan")[1]
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "Kubla Khan (Opening)",
        "author": "Samuel Taylor Coleridge",
        "author_dates": "1772–1834",
        "date": "1797 (pub. 1816)",
        "origin": "England",
        "tradition": "English Romantic",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Christabel; Kubla Khan; The Pains of Sleep, 1816)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening 18 lines ('In Xanadu did Kubla Khan / A stately pleasure-dome decree...') of Coleridge's 54-line visionary fragment.",
        "lines": take_verse_lines(kubla, 18),
        "bio": "English poet, critic, and philosopher who co-founded the Romantic Movement with William Wordsworth in Lyrical Ballads (1798).",
    })

    dover = extract_poem_blocks("The poetical works of Matthew Arnold/Dover Beach")[0]
    dover_st = split_stanzas(dover)
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "Dover Beach (Opening & Closing)",
        "author": "Matthew Arnold",
        "author_dates": "1822–1888",
        "date": "c. 1851 (pub. 1867)",
        "origin": "England",
        "tradition": "Victorian Lyric",
        "gender": "Male",
        "source": "Public Domain (Wikisource / New Poems, 1867)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening 14 lines and closing 6 lines ('Ah, love, let us be true...') of Arnold's 37-line Victorian meditation.",
        "lines": join_stanzas([dover_st[0][:14], dover_st[-1][-6:]]),
        "bio": "English poet and cultural critic whose elegiac verse confronts modern religious doubt and historical transition.",
    })

    # Additional 19th-c. classics (Tennyson, Browning, Shelley, Poe, Clough, Housman, Hardy, D.G. Rossetti, Kipling)
    tenn_bio = (
        "Victorian Poet Laureate of the United Kingdom, acclaimed for musical prosody, elegiac "
        "depth, and Arthurian mythmaking."
    )
    uly = extract_poem_blocks("Poems (Tennyson, 1843)/Volume 2/Ulysses")[0]
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "Ulysses (Closing Passage)",
        "author": "Alfred, Lord Tennyson",
        "author_dates": "1809–1892",
        "date": "1833 (pub. 1842)",
        "origin": "England",
        "tradition": "Victorian Dramatic Monologue",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Poems, 1842)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Closing 16 lines ('Come, my friends, / 'Tis not too late to seek a newer world...') of Tennyson's 70-line monologue.",
        "lines": [l for l in uly[-17:] if l.strip()][:16],
        "bio": tenn_bio,
    })

    brow_bio = (
        "Victorian English poet famous for dramatic monologues, psychological portraiture, and "
        "condensed lyric intensity."
    )
    mld = fetch_pdb("Robert Browning", "My Last Duchess")
    if mld:
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "My Last Duchess (Opening)",
            "author": "Robert Browning",
            "author_dates": "1812–1889",
            "date": "1842",
            "origin": "England",
            "tradition": "Victorian Dramatic Monologue",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Dramatic Lyrics, 1842)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Opening 18 lines of Browning's 56-line Renaissance dramatic monologue.",
            "lines": take_verse_lines(mld, 18),
            "bio": brow_bio,
        })

    shelley_bio = (
        "Major English Romantic poet known for radical political vision, lyrical intensity, "
        "and philosophical idealism."
    )
    west = fetch_pdb("Percy Bysshe Shelley", "Ode to the West Wind")
    if west:
        w_st = split_stanzas(west)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "Ode to the West Wind — Part I",
            "author": "Percy Bysshe Shelley",
            "author_dates": "1792–1822",
            "date": "1819 (pub. 1820)",
            "origin": "England",
            "tradition": "English Romantic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Prometheus Unbound, 1820)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Complete Part I (14-line terza rima sonnet stanza) of Shelley's five-part 'Ode to the West Wind'.",
            "lines": join_stanzas(w_st[:5]),
            "bio": shelley_bio,
        })
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "Ode to the West Wind — Part V",
            "author": "Percy Bysshe Shelley",
            "author_dates": "1792–1822",
            "date": "1819 (pub. 1820)",
            "origin": "England",
            "tradition": "English Romantic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / Prometheus Unbound, 1820)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Complete closing Part V ('Make me thy lyre, even as the forest is...', 14 lines) of Shelley's ode.",
            "lines": join_stanzas(w_st[-5:]),
            "bio": shelley_bio,
        })

    poe_bio = (
        "American writer, poet, and critic whose musical, melancholic lyrics and Gothic "
        "aesthetics deeply shaped French Symbolism."
    )
    raven = fetch_pdb("Edgar Allan Poe", "The Raven")
    if raven:
        r_st = split_stanzas(raven)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "The Raven (Opening Three Stanzas)",
            "author": "Edgar Allan Poe",
            "author_dates": "1809–1849",
            "date": "1845",
            "origin": "United States",
            "tradition": "American Romantic / Gothic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / 1845)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Opening three six-line stanzas (18 of 108 lines) of Poe's 1845 narrative lyric.",
            "lines": join_stanzas(r_st[:3]),
            "bio": poe_bio,
        })
    annabel = fetch_pdb("Edgar Allan Poe", "Annabel Lee")
    if annabel:
        al_st = split_stanzas(annabel)
        candidates.append({
            "era_dir": "05_nineteenth_century",
            "title": "Annabel Lee (Opening Two Stanzas)",
            "author": "Edgar Allan Poe",
            "author_dates": "1809–1849",
            "date": "1849",
            "origin": "United States",
            "tradition": "American Romantic / Gothic",
            "gender": "Male",
            "source": "Public Domain (PoetryDB / 1849)",
            "copyright_status": "public_domain",
            "is_excerpt": True,
            "editorial_note": "Opening two stanzas (12 of 41 lines) of Poe's last complete poem.",
            "lines": join_stanzas(al_st[:2]),
            "bio": poe_bio,
        })

    # Clough
    clough_lines = extract_poem_blocks("The Poems and Prose Remains of Arthur Hugh Clough/Volume 2/Say not the struggle nought availeth")[0]
    clough_clean = [l for l in clough_lines if not l.isupper() or len(l) > 45]
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "Say Not the Struggle Nought Availeth",
        "author": "Arthur Hugh Clough",
        "author_dates": "1819–1861",
        "date": "1849 (pub. 1855)",
        "origin": "England",
        "tradition": "Victorian Lyric",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Poems and Prose Remains, 1869)",
        "copyright_status": "public_domain",
        "lines": take_verse_lines(clough_clean, 16),
        "bio": "English Victorian poet and educator, friend of Matthew Arnold, remembered for skeptical, resilient lyrics including 'Say Not the Struggle Nought Availeth.'",
    })

    # Dante Gabriel Rossetti (+2)
    dgr_bio = (
        "English poet, painter, and co-founder of the Pre-Raphaelite Brotherhood, celebrated for "
        "the sensuous, painterly sonnet sequence The House of Life."
    )
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "The Sonnet (\"A Sonnet is a moment's monument\")",
        "author": "Dante Gabriel Rossetti",
        "author_dates": "1828–1882",
        "date": "1880 (book 1881)",
        "origin": "England",
        "tradition": "Victorian / Pre-Raphaelite",
        "gender": "Male",
        "source": "Public Domain (Ballads and Sonnets, 1881)",
        "copyright_status": "public_domain",
        "lines": [
            "A Sonnet is a moment’s monument,—",
            "Memorial from the Soul’s eternity",
            "To one dead deathless hour. Look that it be,",
            "Whether for lustral rite or dire portent,",
            "Of its own arduous fulness reverent:",
            "Carve it in ivory or in ebony,",
            "As Day or Night may rule; and let Time see",
            "Its flowering crest impearled and orient.",
            "",
            "A Sonnet is a coin: its face reveals",
            "The soul,—its converse, to what Power ’tis due:—",
            "Whether for tribute to the august appeals",
            "Of Life, or dower in Love’s high retinue,",
            "It serve; or, ’mid the dark wharf’s cavernous breath,",
            "In Charon’s palm it pay the toll to Death.",
        ],
        "bio": dgr_bio,
    })
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "Silent Noon (The House of Life, Sonnet XIX)",
        "author": "Dante Gabriel Rossetti",
        "author_dates": "1828–1882",
        "date": "1871 (rev. 1881)",
        "origin": "England",
        "tradition": "Victorian / Pre-Raphaelite",
        "gender": "Male",
        "source": "Public Domain (Ballads and Sonnets, 1881)",
        "copyright_status": "public_domain",
        "lines": [
            "Your hands lie open in the long fresh grass,—",
            "The finger-points look through like rosy blooms:",
            "Your eyes smile peace. The pasture gleams and glooms",
            "’Neath billowing skies that scatter and amass.",
            "All round our nest, far as the eye can pass,",
            "Are golden kingcup-fields with silver edge",
            "Where the cow-parsley skirts the hawthorn-hedge.",
            "’Tis visible silence, still as the hour-glass.",
            "",
            "Deep in the sun-searched growths the dragon-fly",
            "Hangs like a blue thread loosened from the sky:—",
            "So this wing’d hour is dropt to us from above.",
            "Oh! clasp we to our hearts, for deathless dower,",
            "This close-companioned inarticulate hour,",
            "When twofold silence was the song of love.",
        ],
        "bio": dgr_bio,
    })

    # A. E. Housman (+8 from A Shropshire Lad, 1896)
    housman_bio = (
        "English classical scholar and poet whose slim, crystalline volume A Shropshire Lad (1896) "
        "captures youth, mortality, and English pastoral stoicism."
    )
    for page, title, cap, orig in [
        ("A Shropshire Lad/Loveliest of trees, the cherry now", "Loveliest of trees, the cherry now", 20, 12),
        ("A Shropshire Lad/When I was one-and-twenty", "When I was one-and-twenty", 20, 16),
        ("A Shropshire Lad/With rue my heart is laden", "With rue my heart is laden", 20, 8),
        ("A Shropshire Lad/Into my heart an air that kills", "Into my heart an air that kills", 20, 8),
        ("A Shropshire Lad/Bredon Hill", "Bredon Hill (Opening)", 15, 35),
        ("A Shropshire Lad/Is my team ploughing", "Is my team ploughing (Opening)", 16, 32),
        ("A Shropshire Lad/To an Athlete Dying Young", "To an Athlete Dying Young (Opening)", 16, 28),
        ("A Shropshire Lad/Reveille", "Reveille (Opening)", 16, 24),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            raw = join_stanzas(blks) if len(blks) > 1 else blks[0]
            lines = take_verse_lines(raw, cap)
            is_ex = "Opening" in title
            candidates.append({
                "era_dir": "05_nineteenth_century",
                "title": title,
                "author": "A. E. Housman",
                "author_dates": "1859–1936",
                "date": "1896",
                "origin": "England",
                "tradition": "Late Victorian / Edwardian Lyric",
                "gender": "Male",
                "source": "Public Domain (Wikisource / A Shropshire Lad, 1896)",
                "copyright_status": "public_domain",
                "is_excerpt": is_ex,
                "editorial_note": f"Opening {cap} lines (of {orig}) from Housman's A Shropshire Lad (1896)." if is_ex else "",
                "lines": lines,
                "bio": housman_bio,
            })

    # Thomas Hardy (+8 from Wessex Poems & The Darkling Thrush)
    hardy_bio = (
        "English novelist and poet of Wessex whose austere, deeply musical verses bridge Victorian "
        "doubt and twentieth-century modernism."
    )
    thrush = extract_poem_blocks("The Darkling Thrush")[0]
    candidates.append({
        "era_dir": "05_nineteenth_century",
        "title": "The Darkling Thrush (Opening & Closing)",
        "author": "Thomas Hardy",
        "author_dates": "1840–1928",
        "date": "1900",
        "origin": "England",
        "tradition": "Late Victorian / Early Modernist",
        "gender": "Male",
        "source": "Public Domain (Wikisource / Poems of the Past and the Present, 1901)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening and closing eight-line stanzas (16 of 32 lines) of Hardy's century-turn lyric (Dec. 31, 1900).",
        "lines": join_stanzas([thrush[:8], thrush[-8:]]),
        "bio": hardy_bio,
    })
    for page, title in [
        ("Wessex Poems and Other Verses/Hap", "Hap"),
        ("Wessex Poems and Other Verses/Neutral Tones", "Neutral Tones"),
        ("Wessex Poems and Other Verses/\"I Look into my Glass\"", "I Look into My Glass"),
        ("Wessex Poems and Other Verses/A Meeting with Despair", "A Meeting with Despair"),
        ("Wessex Poems and Other Verses/A Confession to a Friend in Trouble", "A Confession to a Friend in Trouble"),
        ("Wessex Poems and Other Verses/At a Bridal", "At a Bridal"),
        ("Wessex Poems and Other Verses/\"In Vision I Roamed\"", "In Vision I Roamed"),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            raw = join_stanzas(blks)
            # Strip repeated title header if present
            cleaned = [l for l in raw if not (l.isupper() and len(l) < 40 and "." in l or l.strip(".").lower() == title.lower())]
            lines = take_verse_lines(cleaned, 20)
            vc = sum(1 for l in lines if l.strip())
            if 4 <= vc <= 20:
                candidates.append({
                    "era_dir": "05_nineteenth_century",
                    "title": title,
                    "author": "Thomas Hardy",
                    "author_dates": "1840–1928",
                    "date": "1898",
                    "origin": "England",
                    "tradition": "Late Victorian / Early Modernist",
                    "gender": "Male",
                    "source": "Public Domain (Wikisource / Wessex Poems, 1898)",
                    "copyright_status": "public_domain",
                    "lines": lines,
                    "bio": hardy_bio,
                })

    # Rudyard Kipling (+4 from The Seven Seas)
    kipling_bio = (
        "British writer, poet, and 1907 Nobel laureate born in Bombay, famed for rhythmic ballads, "
        "Barrack-Room verse, and imperial-era storytelling."
    )
    for page, title, cap in [
        ("The Seven Seas/L'Envoi", "L'Envoi (\"When Earth's last picture is painted\")", 20),
        ("The Seven Seas/Anchor Song", "Anchor Song (Opening)", 16),
        ("The Seven Seas/Dedication", "Dedication (To the City of Bombay)", 20),
        ("The Seven Seas/The Flowers", "The Flowers (Opening)", 16),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            raw = join_stanzas(blks)
            lines = take_verse_lines(raw, cap)
            is_ex = "Opening" in title
            vc = sum(1 for l in lines if l.strip())
            if 4 <= vc <= 20:
                candidates.append({
                    "era_dir": "05_nineteenth_century",
                    "title": title,
                    "author": "Rudyard Kipling",
                    "author_dates": "1865–1936",
                    "date": "1896",
                    "origin": "India / England",
                    "tradition": "Late Victorian Ballad",
                    "gender": "Male",
                    "source": "Public Domain (Wikisource / The Seven Seas, 1896)",
                    "copyright_status": "public_domain",
                    "is_excerpt": is_ex,
                    "editorial_note": f"Opening {cap} lines from Kipling's The Seven Seas (1896)." if is_ex else "",
                    "lines": lines,
                    "bio": kipling_bio,
                })

    # 5. Extra Era 06 Early 20th Century (+20 from Wikisource: Vachel Lindsay, Williams, McKay, Sandburg, Masters)
    lindsay_bio = (
        "American poet from Springfield, Illinois, celebrated for chant-like, jazz- and gospel-inflected "
        "performance poetry such as 'General William Booth Enters into Heaven' (1913)."
    )
    booth = extract_poem_blocks("General William Booth enters into Heaven, and other poems/General William Booth enters into Heaven")[0]
    booth_clean = [l for l in booth[2:] if not l.startswith("[")]
    candidates.append({
        "era_dir": "06_early_twentieth_century",
        "title": "General William Booth Enters into Heaven (Opening)",
        "author": "Vachel Lindsay",
        "author_dates": "1879–1931",
        "date": "1913",
        "origin": "United States",
        "tradition": "American Modernism / Performance Poetry",
        "gender": "Male",
        "source": "Public Domain (Wikisource / General William Booth Enters into Heaven, 1913)",
        "copyright_status": "public_domain",
        "is_excerpt": True,
        "editorial_note": "Opening 18 lines of Lindsay's percussive 1913 chant-poem.",
        "lines": take_verse_lines(booth_clean, 18),
        "bio": lindsay_bio,
    })
    for page, title in [
        ("General William Booth enters into Heaven, and other poems/A Net to Snare the Moonlight", "A Net to Snare the Moonlight"),
        ("General William Booth enters into Heaven, and other poems/At Mass", "At Mass"),
        ("General William Booth enters into Heaven, and other poems/Caught in a Net", "Caught in a Net"),
        ("General William Booth enters into Heaven, and other poems/Beyond the Moon", "Beyond the Moon"),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            raw = join_stanzas(blks)
            if 4 <= sum(1 for l in raw if l.strip()) <= 20:
                candidates.append({
                    "era_dir": "06_early_twentieth_century",
                    "title": title,
                    "author": "Vachel Lindsay",
                    "author_dates": "1879–1931",
                    "date": "1913",
                    "origin": "United States",
                    "tradition": "American Modernism / Performance Poetry",
                    "gender": "Male",
                    "source": "Public Domain (Wikisource / General William Booth Enters into Heaven, 1913)",
                    "copyright_status": "public_domain",
                    "lines": raw,
                    "bio": lindsay_bio,
                })

    wcw_bio = (
        "American modernist poet and pediatrician in Rutherford, New Jersey, who championed "
        "plainspoken American speech and 'no ideas but in things.'"
    )
    for page in [
        "Al Que Quiere!/Gulls",
        "Al Que Quiere!/History",
        "Al Que Quiere!/In Harbor",
        "Al Que Quiere!/Invitation",
        "Al Que Quiere!/Libertad! Igualdad! Fraternidad!",
        "Al Que Quiere!/Love Song (1st)",
    ]:
        blks = extract_poem_blocks(page)
        if blks and sum(1 for l in blks[0] if l.strip()) <= 20:
            candidates.append({
                "era_dir": "06_early_twentieth_century",
                "title": page.split("/")[-1],
                "author": "William Carlos Williams",
                "author_dates": "1883–1963",
                "date": "1917",
                "origin": "United States",
                "tradition": "American Modernist / Imagism",
                "gender": "Male",
                "source": "Public Domain (Wikisource / Al Que Quiere!, 1917)",
                "copyright_status": "public_domain",
                "lines": blks[0],
                "bio": wcw_bio,
            })

    mckay_bio = (
        "Jamaican-born writer and foundational figure of the Harlem Renaissance who forged "
        "militant protest sonnets and nostalgic island lyrics."
    )
    for page in [
        "Harlem Shadows/December, 1919",
        "Harlem Shadows/Enslaved",
        "Harlem Shadows/Flower of Love",
        "Harlem Shadows/French Leave",
        "Harlem Shadows/Futility",
        "Harlem Shadows/Heritage",
        "Harlem Shadows/Home Thoughts",
        "Harlem Shadows/Homing Swallows",
        "Harlem Shadows/I Know my Soul",
        "Harlem Shadows/I Shall Return",
    ]:
        blks = extract_poem_blocks(page)
        if blks and sum(1 for l in blks[0] if l.strip()) <= 20:
            candidates.append({
                "era_dir": "06_early_twentieth_century",
                "title": page.split("/")[-1],
                "author": "Claude McKay",
                "author_dates": "1889–1948",
                "date": "1922",
                "origin": "Jamaica / United States",
                "tradition": "Harlem Renaissance",
                "gender": "Male",
                "source": "Public Domain (Wikisource / Harlem Shadows, 1922)",
                "copyright_status": "public_domain",
                "lines": blks[0],
                "bio": mckay_bio,
            })

    # 6. Era 07 Post-1930 substantial verified additions (+10)
    era07_extras = [
        {
            "title": "Do not go gentle into that good night (Opening)",
            "author": "Dylan Thomas",
            "author_dates": "1914–1953",
            "date": "1951",
            "origin": "Wales",
            "tradition": "Modernist / Neo-Romantic Welsh",
            "gender": "Male",
            "source": "Fair-use excerpt from In Country Sleep (New Directions, 1952)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening three tercets (9 of 19 lines) of Thomas's celebrated villanelle addressed to his dying father.",
            "lines": [
                "Do not go gentle into that good night,",
                "Old age should burn and rave at close of day;",
                "Rage, rage against the dying of the light.",
                "",
                "Though wise men at their end know dark is right,",
                "Because their words had forked no lightning they",
                "Do not go gentle into that good night.",
                "",
                "Good men, the last wave by, crying how bright",
                "Their frail deeds might have danced in a green bay,",
                "Rage, rage against the dying of the light.",
            ],
            "bio": "Welsh poet and broadcaster renowned for incandescent, musical, and mythically charged lyrics exploring birth, nature, and mortality.",
        },
        {
            "title": "One Art (Opening)",
            "author": "Elizabeth Bishop",
            "author_dates": "1911–1979",
            "date": "1976",
            "origin": "United States",
            "tradition": "Twentieth-Century American Lyric",
            "gender": "Female",
            "source": "Fair-use excerpt from Geography III (Farrar, Straus and Giroux, 1976)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening three tercets (9 of 19 lines) of Bishop's villanelle on loss and mastery.",
            "lines": [
                "The art of losing isn't hard to master;",
                "so many things seem filled with the intent",
                "to be lost that their loss is no disaster.",
                "",
                "Lose something every day. Accept the fluster",
                "of lost door keys, the hour badly spent.",
                "The art of losing isn't hard to master.",
                "",
                "Then practice losing farther, losing faster:",
                "places, and names, and where it was you meant",
                "to travel. None of these will bring disaster.",
            ],
            "bio": "Pulitzer Prize–winning American poet and U.S. Poet Laureate celebrated for crystalline observation, geographic breadth, and understated emotional depth.",
        },
        {
            "title": "The Shield of Achilles (Opening)",
            "author": "W. H. Auden",
            "author_dates": "1907–1973",
            "date": "1952 (book 1955)",
            "origin": "England / United States",
            "tradition": "Twentieth-Century Modernist",
            "gender": "Male",
            "source": "Fair-use excerpt from The Shield of Achilles (Random House, 1955)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening 12 lines of Auden's 67-line modern inversion of Homer's Iliad Book XVIII.",
            "lines": [
                "She looked over his shoulder",
                "For vines and olive trees,",
                "Marble well-governed cities",
                "And ships upon untamed seas,",
                "But there on the shining metal",
                "His hands had put instead",
                "An artificial wilderness",
                "And a sky like lead.",
                "",
                "A plain without a feature, bare and brown,",
                "No blade of grass, no sign of neighborhood,",
                "Nothing to eat and nowhere to sit down,",
                "Yet, congregated on its blankness, stood",
            ],
            "bio": "Anglo-American poet, essayist, and dramatist celebrated for dazzling formal mastery and moral diagnosis of the twentieth century.",
        },
        {
            "title": "The Place Where We Are Right (Excerpt)",
            "author": "Yehuda Amichai",
            "author_dates": "1924–2000",
            "date": "1968",
            "origin": "Israel",
            "tradition": "Modern Hebrew Poetry",
            "gender": "Male",
            "original_language": "Hebrew",
            "translator": "Chana Bloch and Stephen Mitchell",
            "source": "Fair-use excerpt from The Selected Poetry of Yehuda Amichai (University of California Press, 1996)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening two stanzas (6 of 12 lines) of Amichai's celebrated plea against dogmatic certainty.",
            "lines": [
                "From the place where we are right",
                "flowers will never grow",
                "in the spring.",
                "",
                "The place where we are right",
                "is hard and trampled",
                "like a yard.",
            ],
            "bio": "Israeli poet widely regarded as one of the finest modern Hebrew poets, known for colloquial intimacy and ironic tenderness toward war and Jerusalem.",
        },
        {
            "title": "Ars Poetica? (Opening)",
            "author": "Czesław Miłosz",
            "author_dates": "1911–2004",
            "date": "1968",
            "origin": "Poland / Lithuania",
            "tradition": "Twentieth-Century Polish Poetry",
            "gender": "Male",
            "original_language": "Polish",
            "translator": "Czesław Miłosz and Lillian Vallee",
            "source": "Fair-use excerpt from Bells in Winter (Ecco Press, 1978)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening 9 lines of Miłosz's 45-line reflection on the limits and necessity of poetic form.",
            "lines": [
                "I have always aspired to a more spacious form",
                "that would be free from the claims of poetry or prose",
                "and would let us understand each other",
                "without exposing the author or reader",
                "to sublime agonies.",
                "In the very essence of poetry there is something indecent:",
                "a thing is brought forth which we didn't know we had in us,",
                "so we blink our eyes, as if a tiger had sprung out",
                "and stood in the light, lashing his tail.",
            ],
            "bio": "Polish-Lithuanian poet, essayist, and 1980 Nobel laureate whose verse bears moral witness to twentieth-century European catastrophe and exile.",
        },
        {
            "title": "Planetarium (Opening)",
            "author": "Adrienne Rich",
            "author_dates": "1929–2012",
            "date": "1968 (book 1971)",
            "origin": "United States",
            "tradition": "Contemporary American / Feminist Poetry",
            "gender": "Female",
            "source": "Fair-use excerpt from The Will to Change (W. W. Norton, 1971)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening 10 lines of Rich's tribute to astronomer Caroline Herschel from The Will to Change (1971).",
            "lines": [
                "A woman in the shape of a monster",
                "a monster in the shape of a woman",
                "the skies are full of them",
                "a woman “in the snow",
                "among the Clocks and instruments",
                "or measuring the ground with poles”",
                "in her 98 years to discover",
                "8 comets",
                "she whom the moon ruled",
                "like us",
            ],
            "bio": "American poet, essayist, and feminist theorist whose landmark collections transformed contemporary lyric verse through political clarity and self-examination.",
        },
        {
            "title": "High Windows (Opening)",
            "author": "Philip Larkin",
            "author_dates": "1922–1985",
            "date": "1967 (book 1974)",
            "origin": "England",
            "tradition": "The Movement / Post-War British",
            "gender": "Male",
            "source": "Fair-use excerpt from High Windows (Faber and Faber, 1974)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening three quatrains (12 of 20 lines) of Larkin's generational meditation 'High Windows' (1974).",
            "lines": [
                "When I see a couple of kids",
                "And guess he’s fucking her and she’s",
                "Taking pills or wearing a diaphragm,",
                "I know this is paradise",
                "Everyone old has dreamed of all their lives—",
                "Bonds and gestures pushed to one side",
                "Like an outdated combine harvester,",
                "And everyone young going down the long slide",
                "To happiness, endlessly. I wonder if",
                "Anyone looked at me, forty years back,",
                "And thought, That’ll be the life;",
                "No God any more, or sweating in the dark",
            ],
            "bio": "English poet, novelist, and university librarian at Hull, central figure of 'The Movement' famed for wry, formal clarity on ordinary British life.",
        },
        {
            "title": "The Thought-Fox (Opening)",
            "author": "Ted Hughes",
            "author_dates": "1930–1998",
            "date": "1957",
            "origin": "England",
            "tradition": "Post-War British Poetry",
            "gender": "Male",
            "source": "Fair-use excerpt from The Hawk in the Rain (Faber and Faber, 1957)",
            "copyright_status": "fair_use_excerpt",
            "is_excerpt": True,
            "editorial_note": "Opening three stanzas (12 of 24 lines) of Hughes's signature poem on poetic inspiration.",
            "lines": [
                "I imagine this midnight moment’s forest:",
                "Something else is alive",
                "Beside the clock’s loneliness",
                "And this blank page where my fingers move.",
                "Through the window I see no star:",
                "Something more near",
                "Though deeper within darkness",
                "Is entering the loneliness:",
                "Cold, delicately as the dark snow,",
                "A fox’s nose touches twig, leaf;",
                "Two eyes serve a movement, that now",
                "And again now, and now, and now.",
            ],
            "bio": "English poet and British Poet Laureate (1984–1998) whose visceral animal and landscape poems draw on Yorkshire nature and myth.",
        },
    ]
    for item in era07_extras:
        item["era_dir"] = "07_mid_to_contemporary"
        candidates.append(item)

    # Extra Sandburg / Williams / McKay buffer in case any candidate skips or we need a few more to reach 1200
    sandburg_bio = (
        "Three-time Pulitzer Prize–winning American poet, biographer, and folklorist from Illinois, "
        "celebrated for Whitmanesque free verse capturing industrial Midwest life."
    )
    for page in [
        "Chicago Poems/A Coin",
        "Chicago Poems/A Fence",
        "Chicago Poems/A Sphinx",
        "Chicago Poems/Back Yard",
        "Chicago Poems/Blacklisted",
        "Chicago Poems/And They Obey",
        "Chicago Poems/Anna Imroth",
        "Chicago Poems/Bronzes",
    ]:
        blks = extract_poem_blocks(page)
        if blks and sum(1 for l in blks[0] if l.strip()) <= 20:
            candidates.append({
                "era_dir": "06_early_twentieth_century",
                "title": page.split("/")[-1],
                "author": "Carl Sandburg",
                "author_dates": "1878–1967",
                "date": "1916",
                "origin": "United States",
                "tradition": "American Modernism / Chicago Renaissance",
                "gender": "Male",
                "source": "Public Domain (Wikisource / Chicago Poems, 1916)",
                "copyright_status": "public_domain",
                "lines": blks[0],
                "bio": sandburg_bio,
            })

    # Add extra Hardy / Housman / Tennyson / Browning / Shelley if needed
    for page, title in [
        ("Wessex Poems and Other Verses/Amabel", "Amabel (Opening)"),
        ("Wessex Poems and Other Verses/A Sign-Seeker", "A Sign-Seeker (Opening)"),
        ("Wessex Poems and Other Verses/She", "She"),
        ("Wessex Poems and Other Verses/Her Immortality", "Her Immortality (Opening)"),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            raw = join_stanzas(blks)
            lines = take_verse_lines(raw, 16)
            vc = sum(1 for l in lines if l.strip())
            if 4 <= vc <= 20:
                candidates.append({
                    "era_dir": "05_nineteenth_century",
                    "title": title,
                    "author": "Thomas Hardy",
                    "author_dates": "1840–1928",
                    "date": "1898",
                    "origin": "England",
                    "tradition": "Late Victorian / Early Modernist",
                    "gender": "Male",
                    "source": "Public Domain (Wikisource / Wessex Poems, 1898)",
                    "copyright_status": "public_domain",
                    "is_excerpt": "Opening" in title,
                    "editorial_note": "Opening 16 lines from Hardy's Wessex Poems (1898)." if "Opening" in title else "",
                    "lines": lines,
                    "bio": hardy_bio,
                })

    added = 0
    for item in candidates:
        if total + added >= 1200:
            break
        auth = item["author"]
        title = item["title"]
        lines = item["lines"]
        vc = sum(1 for l in lines if l.strip())
        if vc == 0 or vc > 20:
            continue
        if ac[auth] >= 20:
            continue
        pair = (auth.lower(), re.sub(r"\W+", "", title.lower()))
        if pair in pairs:
            continue
        norm = re.sub(r"\s+", " ", " ".join(l for l in lines if l.strip()).lower()).strip()
        if norm in texts:
            continue
        write_poem_file(
            era_dir=item["era_dir"],
            title=title,
            author=auth,
            author_dates=item["author_dates"],
            date=item["date"],
            origin=item["origin"],
            tradition=item["tradition"],
            gender=item["gender"],
            original_language=item.get("original_language", "English"),
            translator=item.get("translator", ""),
            source=item["source"],
            copyright_status=item["copyright_status"],
            lines=lines,
            bio=item["bio"],
            is_collection=bool(item.get("is_collection", False)),
            is_excerpt=bool(item.get("is_excerpt", False)),
            editorial_note=item.get("editorial_note", ""),
        )
        ac[auth] += 1
        pairs.add(pair)
        texts.add(norm)
        added += 1

    print(f"Added {added} new entries. Total is now {total + added}.")


if __name__ == "__main__":
    run()
