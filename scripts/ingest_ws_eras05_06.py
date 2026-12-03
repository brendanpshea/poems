"""Ingest verified 19th-century and early 20th-century (1901-1930) public-domain poems from Wikisource."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import fetch_wikisource_wikitext, write_poem_file
from ws_extract import extract_poem_blocks, extract_prose_poem_paragraphs, list_subpages

SKIP_SUBSTRS = ("front matter", "contents", "index", "preface", "introduction", "note", "appendix", "dedication", "biographical")


def clean_ws_block(lines: list[str], title: str) -> list[str]:
    out = list(lines)
    t_norm = re.sub(r"\W+", "", title.lower())
    while out:
        first = out[0].strip()
        if not first:
            out.pop(0)
            continue
        f_norm = re.sub(r"\W+", "", first.lower())
        if (
            f_norm == t_norm
            or re.fullmatch(r"[ivxlcdm]+\.?", first.lower())
            or re.fullmatch(r"\d+\.?", first)
            or (first.isupper() and len(first) < 60)
        ):
            out.pop(0)
            continue
        break
    while out and not out[-1].strip():
        out.pop()
    return out


def ingest_collection(
    *,
    prefixes: list[str],
    limit: int,
    era_dir: str,
    author: str,
    author_dates: str,
    date: str,
    origin: str,
    tradition: str,
    gender: str,
    original_language: str,
    translator: str,
    source: str,
    bio: str,
    preferred: list[str] | None = None,
    use_prose: bool = False,
    min_lines: int = 3,
) -> int:
    candidates: list[str] = []
    for pref in prefixes:
        candidates.extend(list_subpages(pref, 200))

    filtered: list[str] = []
    seen_t = set()
    for c in candidates:
        low = c.lower()
        if any(w in low for w in SKIP_SUBSTRS):
            continue
        title = c.split("/")[-1].strip()
        tkey = re.sub(r"\W+", "", title.lower())
        if not tkey or tkey in seen_t:
            continue
        seen_t.add(tkey)
        filtered.append(c)

    ordered: list[str] = []
    used = set()
    if preferred:
        for p in preferred:
            pl = p.lower()
            for c in filtered:
                if c not in used and pl in c.lower():
                    ordered.append(c)
                    used.add(c)
                    break
    for c in filtered:
        if c not in used:
            ordered.append(c)
            used.add(c)

    written = 0
    for page in ordered:
        if written >= limit:
            break
        title = page.split("/")[-1].strip().strip('"')
        if use_prose:
            lines = extract_prose_poem_paragraphs(page)
        else:
            blks = extract_poem_blocks(page)
            if not blks:
                continue
            lines = clean_ws_block(blks[0], title)
        vc = sum(1 for l in lines if l.strip())
        if vc < min_lines or vc > 20:
            continue
        if len(title) <= 3 and title.isdigit():
            display_title = f"{source.split('/')[-1].split(',')[0].strip(' )')} — No. {title}"
        else:
            display_title = title
        write_poem_file(
            era_dir=era_dir,
            title=display_title,
            author=author,
            author_dates=author_dates,
            date=date,
            origin=origin,
            tradition=tradition,
            gender=gender,
            original_language=original_language,
            translator=translator,
            source=source,
            copyright_status="public_domain",
            lines=lines,
            bio=bio,
        )
        written += 1
    print(f"  {author}: {written}", flush=True)
    return written


def ingest_specific_pages(
    pages: list[tuple[str, str]],
    *,
    era_dir: str,
    author: str,
    author_dates: str,
    date: str,
    origin: str,
    tradition: str,
    gender: str,
    original_language: str,
    translator: str,
    source: str,
    bio: str,
) -> int:
    written = 0
    for page, title in pages:
        blks = extract_poem_blocks(page)
        if not blks:
            continue
        lines = clean_ws_block(blks[0], title)
        vc = sum(1 for l in lines if l.strip())
        if vc < 3 or vc > 20:
            continue
        write_poem_file(
            era_dir=era_dir,
            title=title,
            author=author,
            author_dates=author_dates,
            date=date,
            origin=origin,
            tradition=tradition,
            gender=gender,
            original_language=original_language,
            translator=translator,
            source=source,
            copyright_status="public_domain",
            lines=lines,
            bio=bio,
        )
        written += 1
    print(f"  {author} (specific): {written}", flush=True)
    return written


def run() -> None:
    print("=== Era 05 Supplements ===", flush=True)
    ingest_collection(
        prefixes=["Poems, in Two Volumes (Wordsworth, 1807)/", "Lyrical Ballads (1800)/"],
        limit=14,
        era_dir="05_nineteenth_century",
        author="William Wordsworth",
        author_dates="1770–1850",
        date="1798–1807",
        origin="England",
        tradition="English Romantic",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Poems, in Two Volumes, 1807 & Lyrical Ballads, 1800)",
        bio="Co-founder of English Romanticism with Samuel Taylor Coleridge and Poet Laureate (1843–1850), celebrated for lyrics of nature, memory, and ordinary life.",
        preferred=["Westminster Bridge", "The World is too much with us", "My heart leaps up", "She dwelt among", "A slumber did my spirit seal", "Lucy", "To the Cuckoo", "It is a beauteous evening", "London, 1802", "Nuns fret not", "Scorn not the Sonnet", "I travelled among unknown men"],
    )
    ingest_collection(
        prefixes=["Goblin Market and Other Poems (1862)/"],
        limit=8,
        era_dir="05_nineteenth_century",
        author="Christina Rossetti",
        author_dates="1830–1894",
        date="1862",
        origin="England",
        tradition="Victorian / Pre-Raphaelite",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Goblin Market and Other Poems, 1862)",
        bio="English devotional, romantic, and children's poet associated with the Pre-Raphaelite circle, acclaimed for lyric purity and formal mastery.",
        preferred=["Remember", "Song (When I am dead", "Echo", "Up-hill", "No, Thank You, John", "Mirage", "Shut Out"],
    )
    ingest_collection(
        prefixes=["Lyrics of Lowly Life/"],
        limit=8,
        era_dir="05_nineteenth_century",
        author="Paul Laurence Dunbar",
        author_dates="1872–1906",
        date="1896",
        origin="United States",
        tradition="African American Literature",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Lyrics of Lowly Life, 1896)",
        bio="Trailblazing African American poet and novelist of the late nineteenth century, renowned for both standard English lyrics and dialect verse.",
        preferred=["We Wear the Mask", "Sympathy", "Dreams", "A Prayer", "Night of Love", "Keep a-Pluggin' Away", "Dawn", "After the Quarrel"],
    )
    ingest_collection(
        prefixes=["Poems on Miscellaneous Subjects (Harper, 1857)/"],
        limit=6,
        era_dir="05_nineteenth_century",
        author="Frances Ellen Watkins Harper",
        author_dates="1825–1911",
        date="1857",
        origin="United States",
        tradition="African American / Abolitionist",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Poems on Miscellaneous Subjects, 1857)",
        bio="Abolitionist, suffragist, lecturer, and pioneering African American poet and novelist whose accessible verse championed freedom and racial justice.",
        preferred=["The Slave Auction", "Bury Me in a Free Land", "Ethiopia", "Eliza Harris", "Let the Light Enter"],
    )
    ingest_specific_pages(
        [
            ("The Bengali Book of English Verse/The Lotus (Toru Dutt)", "The Lotus"),
            ("The Bengali Book of English Verse/Baugmaree (Toru Dutt)", "Baugmaree"),
        ],
        era_dir="05_nineteenth_century",
        author="Toru Dutt",
        author_dates="1856–1877",
        date="1876–1882",
        origin="Bengal, India",
        tradition="Indian English Poetry",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / The Bengali Book of English Verse)",
        bio="Pioneering Bengali poet who wrote in English and French, weaving Indian mythology and landscape into classic lyric forms before her death at twenty-one.",
    )

    print("=== Era 06 Early 20th Century (1901-1930) ===", flush=True)
    ingest_collection(
        prefixes=["The Wind Among the Reeds/", "Responsibilities/", "The Wild Swans at Coole (Collection)/"],
        limit=18,
        era_dir="06_early_twentieth_century",
        author="W. B. Yeats",
        author_dates="1865–1939",
        date="1899–1919",
        origin="Ireland",
        tradition="Irish Literary Revival / Modernist",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / pre-1920 collections)",
        bio="Irish poet, dramatist, and 1923 Nobel laureate whose work moved from Celtic Twilight lyricism to austere modernist myth and history.",
        preferred=["He wishes for the Cloths of Heaven", "A Coat", "The Scholars", "An Irish Airman", "When You Are Old", "A Deep-Sworn Vow", "The Song of Wandering Aengus", "To a Friend Whose Work Has Come to Nothing", "The Wild Swans at Coole", "No Second Troy", "On Being Asked for a War Poem", "Memory"],
    )
    ingest_collection(
        prefixes=["A Boy's Will/", "North of Boston/", "Mountain Interval/"],
        limit=16,
        era_dir="06_early_twentieth_century",
        author="Robert Frost",
        author_dates="1874–1963",
        date="1913–1916",
        origin="United States",
        tradition="American Modernist / Pastoral",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / A Boy's Will, North of Boston, Mountain Interval)",
        bio="Four-time Pulitzer Prize–winning American poet whose conversational New England verse pairs deceptive rural simplicity with philosophical tension.",
        preferred=["The Pasture", "The Road Not Taken", "The Oven Bird", "A Time to Talk", "A Patch of Old Snow", "The Wood-Pile", "Mowing", "My November Guest", "Reluctance", "A Prayer in Spring", "Hyla Brook", "Putting in the Seed", "Good Hours"],
    )
    ingest_collection(
        prefixes=["A Few Figs from Thistles (Harper & Brothers, 1922)/", "Second April/"],
        limit=14,
        era_dir="06_early_twentieth_century",
        author="Edna St. Vincent Millay",
        author_dates="1892–1950",
        date="1920–1922",
        origin="United States",
        tradition="American Lyric / Modernist",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / A Few Figs from Thistles & Second April)",
        bio="Pulitzer Prize–winning American lyric poet and playwright celebrated for witty, rebellious Jazz Age verse and masterful sonnets.",
        preferred=["First Fig", "Second Fig", "Recuerdo", "Spring", "City Trees", "Portrait by a Neighbor", "The Penitent", "Daphne", "Grown-Up", "Thursday"],
    )
    ingest_collection(
        prefixes=["The Weary Blues (collection)/"],
        limit=14,
        era_dir="06_early_twentieth_century",
        author="Langston Hughes",
        author_dates="1901–1967",
        date="1926",
        origin="United States",
        tradition="Harlem Renaissance",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / The Weary Blues, 1926)",
        bio="Central figure of the Harlem Renaissance and pioneer of jazz poetry, whose lyrics celebrate Black working-class life, resilience, and vernacular rhythm.",
        preferred=["The Negro Speaks of Rivers", "I, Too", "Dream Variations", "Mother to Son", "Ardella", "As I Grew Older", "Aunt Sue's Stories", "Harlem Night Song", "Suicide's Note", "Poem", "Cross", "Song for a Dark Girl"],
    )
    ingest_collection(
        prefixes=["Gitanjali/"],
        limit=8,
        era_dir="06_early_twentieth_century",
        author="Rabindranath Tagore",
        author_dates="1861–1941",
        date="1912",
        origin="Bengal, India",
        tradition="Bengali / Indian Lyric",
        gender="Male",
        original_language="Bengali",
        translator="Rabindranath Tagore (1912)",
        source="Public Domain (Wikisource / Gitanjali, 1912)",
        bio="Bengali polymath, poet, composer, and 1913 Nobel laureate—the first non-European to win the Nobel Prize in Literature—for Gitanjali.",
        preferred=["Gitanjali/35", "Gitanjali/1", "Gitanjali/11", "Gitanjali/12", "Gitanjali/36", "Gitanjali/50", "Gitanjali/60", "Gitanjali/103"],
        use_prose=True,
    )
    ingest_collection(
        prefixes=["The Gardener (Tagore)/"],
        limit=5,
        era_dir="06_early_twentieth_century",
        author="Rabindranath Tagore",
        author_dates="1861–1941",
        date="1913",
        origin="Bengal, India",
        tradition="Bengali / Indian Lyric",
        gender="Male",
        original_language="Bengali",
        translator="Rabindranath Tagore (1913)",
        source="Public Domain (Wikisource / The Gardener, 1913)",
        bio="Bengali polymath, poet, composer, and 1913 Nobel laureate—the first non-European to win the Nobel Prize in Literature—for Gitanjali.",
    )
    ingest_collection(
        prefixes=["The Golden Threshold/", "The Bird of Time/"],
        limit=10,
        era_dir="06_early_twentieth_century",
        author="Sarojini Naidu",
        author_dates="1879–1949",
        date="1905–1912",
        origin="Hyderabad, India",
        tradition="Indian English Poetry",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / The Golden Threshold, 1905 & The Bird of Time, 1912)",
        bio="Indian independence activist and poet dubbed 'the Nightingale of India,' acclaimed for lyrical depictions of Indian landscapes, folk songs, and festivals.",
        preferred=["Coromandel Fishers", "Palanquin Bearers", "Indian Weavers", "Bangle-sellers", "In the Bazaars of Hyderabad", "Wandering Singers", "Cradle-Song", "Autumn Song", "Village Song", "Ecstasy"],
    )
    ingest_collection(
        prefixes=["Love Songs (1917)/", "Flame and Shadow/"],
        limit=10,
        era_dir="06_early_twentieth_century",
        author="Sara Teasdale",
        author_dates="1884–1933",
        date="1917–1920",
        origin="United States",
        tradition="American Lyric",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Love Songs, 1917 & Flame and Shadow, 1920)",
        bio="American lyric poet awarded the inaugural 1918 Columbia Poetry Prize (precursor to the Pulitzer) for Love Songs, noted for crystalline emotional brevity.",
        preferred=["I Am Not Yours", "Barter", "There Will Come Soft Rains", "The Look", "Let It Be Forgotten", "Night Song at Amalfi", "A Cry", "The Coin", "Water-Lilies", "May Day"],
    )
    ingest_collection(
        prefixes=["Harlem Shadows/"],
        limit=8,
        era_dir="06_early_twentieth_century",
        author="Claude McKay",
        author_dates="1889–1948",
        date="1922",
        origin="Jamaica / United States",
        tradition="Harlem Renaissance",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Harlem Shadows, 1922)",
        bio="Jamaican-born writer and foundational figure of the Harlem Renaissance who forged militant protest sonnets and nostalgic island lyrics.",
        preferred=["If We Must Die", "America", "Harlem Shadows", "The Tropics in New York", "After the Winter", "Outcast", "The White House", "Flame-Heart"],
    )
    ingest_collection(
        prefixes=["Color (Cullen)/"],
        limit=8,
        era_dir="06_early_twentieth_century",
        author="Countee Cullen",
        author_dates="1903–1946",
        date="1925",
        origin="United States",
        tradition="Harlem Renaissance",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Color, 1925)",
        bio="Leading Harlem Renaissance poet known for classical sonnet and quatrain forms examining Black identity, faith, and heritage.",
        preferred=["Yet Do I Marvel", "Incident", "A Brown Girl Dead", "For a Lady I Know", "Tableaux", "Simon the Cyrenian Speaks", "Saturday's Child", "A Song of Praise"],
    )
    ingest_collection(
        prefixes=["Harmonium (Stevens)/"],
        limit=8,
        era_dir="06_early_twentieth_century",
        author="Wallace Stevens",
        author_dates="1879–1955",
        date="1923",
        origin="United States",
        tradition="American Modernist",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Harmonium, 1923)",
        bio="Pulitzer Prize–winning American modernist poet and insurance executive whose Harmonium explores imagination, perception, and reality.",
        preferred=["The Snow Man", "Anecdote of the Jar", "Thirteen Ways of Looking at a Blackbird", "Domination of Black", "The Emperor of Ice-Cream", "Disillusionment of Ten O'Clock", "Tea at the Palaz of Hoon", "Gubbinal"],
    )
    ingest_collection(
        prefixes=["Al Que Quiere!/", "Sour Grapes/", "Spring and All/"],
        limit=10,
        era_dir="06_early_twentieth_century",
        author="William Carlos Williams",
        author_dates="1883–1963",
        date="1917–1923",
        origin="United States",
        tradition="American Modernist / Imagism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Al Que Quiere!, Sour Grapes, Spring and All)",
        bio="American modernist poet and pediatrician in Rutherford, New Jersey, who championed plainspoken American speech and 'no ideas but in things.'",
        preferred=["Chapter XXII", "The Red Wheelbarrow", "Spring and All", "The Great Figure", "The Widow's Lament in Springtime", "Queen-Anne's-Lace", "Danse Russe", "Pastoral", "El Hombre", "Daisy"],
    )
    ingest_collection(
        prefixes=["Nets to Catch the Wind/"],
        limit=6,
        era_dir="06_early_twentieth_century",
        author="Elinor Wylie",
        author_dates="1885–1928",
        date="1921",
        origin="United States",
        tradition="American Lyric / Modernist",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Nets to Catch the Wind, 1921)",
        bio="American poet and novelist admired in the 1920s for chiseled, silvered lyric craftsmanship and ironic poise.",
        preferred=["Velvet Shoes", "The Eagle and the Mole", "Wild Peaches", "August", "Beauty", "Sea Lullaby"],
    )
    ingest_collection(
        prefixes=["Prufrock and Other Observations/"],
        limit=4,
        era_dir="06_early_twentieth_century",
        author="T. S. Eliot",
        author_dates="1888–1965",
        date="1917",
        origin="United States / United Kingdom",
        tradition="Anglo-American Modernism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Prufrock and Other Observations, 1917)",
        bio="St. Louis–born modernist poet, critic, and 1948 Nobel laureate whose early urban miniatures reshaped twentieth-century English verse.",
        preferred=["Morning at the Window", "Aunt Helen", "Cousin Nancy", "The Boston Evening Transcript"],
    )
    ingest_collection(
        prefixes=["Lustra/"],
        limit=6,
        era_dir="06_early_twentieth_century",
        author="Ezra Pound",
        author_dates="1885–1972",
        date="1915–1916",
        origin="United States / Europe",
        tradition="Modernism / Imagism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Lustra, 1916)",
        bio="Expatriate American poet and critic who spearheaded Imagism and Vorticism, transforming modern free verse and poetic translation.",
        preferred=["In a Station of the Metro", "A Pact", "The Garret", "The Garden", "Alba", "Gentildonna"],
        min_lines=2,
    )
    ingest_collection(
        prefixes=["Poems of Rainer Maria Rilke (1918)/"],
        limit=8,
        era_dir="06_early_twentieth_century",
        author="Rainer Maria Rilke",
        author_dates="1875–1926",
        date="1902–1908",
        origin="Prague / Austria",
        tradition="German Modernism",
        gender="Male",
        original_language="German",
        translator="Jessie Lemont (1918)",
        source="Public Domain (Wikisource / Poems of Rainer Maria Rilke, 1918)",
        bio="Bohemian-Austrian poet celebrated as one of the most intense German-language lyricists, exploring solitude, art, and existential transformation.",
        preferred=["Autumnal Day", "Archaic Torso of Apollo", "The Panther", "Autumn", "Initiation", "Evening", "Memory", "Presaging"],
    )
    ingest_collection(
        prefixes=["Tangled Hair/"],
        limit=6,
        era_dir="06_early_twentieth_century",
        author="Yosano Akiko",
        author_dates="1878–1942",
        date="1901",
        origin="Japan",
        tradition="Modern Japanese Tanka",
        gender="Female",
        original_language="Japanese",
        translator="Shio Sakanishi (1935)",
        source="Public Domain (Wikisource / Tangled Hair, trans. 1935)",
        bio="Pioneering modern Japanese feminist, poet, and translator whose passionate 1901 tanka collection Midaregami (Tangled Hair) revolutionized waka.",
    )
    # Book of American Negro Poetry highlights (Georgia Douglas Johnson, Anne Spencer, James Weldon Johnson)
    ingest_specific_pages(
        [
            ("The Book of American Negro Poetry/I Want to Die While You Love Me", "I Want to Die While You Love Me"),
            ("The Book of American Negro Poetry/The Heart of a Woman", "The Heart of a Woman"),
            ("The Book of American Negro Poetry/Calling Dreams", "Calling Dreams"),
            ("The Book of American Negro Poetry/Lost Illusions", "Lost Illusions"),
        ],
        era_dir="06_early_twentieth_century",
        author="Georgia Douglas Johnson",
        author_dates="1880–1966",
        date="1918–1922",
        origin="United States",
        tradition="Harlem Renaissance",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / The Book of American Negro Poetry, 1922)",
        bio="Poet, playwright, and host of Washington, D.C.'s Saturday Nighters literary salon, a vital woman voice of the Harlem Renaissance.",
    )
    ingest_specific_pages(
        [
            ("The Book of American Negro Poetry/At the Carnival", "At the Carnival"),
            ("The Book of American Negro Poetry/Before the Feast of Shushan", "Before the Feast of Shushan"),
        ],
        era_dir="06_early_twentieth_century",
        author="Anne Spencer",
        author_dates="1882–1975",
        date="1920–1922",
        origin="United States",
        tradition="Harlem Renaissance",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / The Book of American Negro Poetry, 1922)",
        bio="Harlem Renaissance poet and civil rights activist based in Lynchburg, Virginia, whose lush garden imagery conceals fierce critique.",
    )


if __name__ == "__main__":
    run()
