"""Ingest additional 1901-1930 substantial poems and stanzas from Wikisource and verified PD texts."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import write_poem_file
from ws_extract import extract_poem_blocks, extract_prose_poem_paragraphs


def run() -> None:
    # 1. Robert Frost (+4 -> total 20)
    frost_bio = (
        "Four-time Pulitzer Prize–winning American poet whose conversational New England verse "
        "pairs deceptive rural simplicity with philosophical tension."
    )
    for page, title, dt in [
        ("New Hampshire, a Poem with Notes and Grace Notes/Stopping by Woods on a Snowy Evening", "Stopping by Woods on a Snowy Evening", "1923"),
        ("New Hampshire, a Poem with Notes and Grace Notes/Nothing Gold Can Stay", "Nothing Gold Can Stay", "1923"),
        ("New Hampshire, a Poem with Notes and Grace Notes/Fire and Ice", "Fire and Ice", "1920 (book 1923)"),
        ("New Hampshire, a Poem with Notes and Grace Notes/For Once, Then, Something", "For Once, Then, Something", "1920 (book 1923)"),
    ]:
        blks = extract_poem_blocks(page)
        if not blks:
            continue
        write_poem_file(
            era_dir="06_early_twentieth_century",
            title=title,
            author="Robert Frost",
            author_dates="1874–1963",
            date=dt,
            origin="United States",
            tradition="American Modernist / Pastoral",
            gender="Male",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / New Hampshire, 1923)",
            copyright_status="public_domain",
            lines=blks[0],
            bio=frost_bio,
        )

    # 2. W. B. Yeats (+2 -> total 20): Sailing to Byzantium in two 16-line halves
    yeats_bio = (
        "Irish poet, dramatist, and 1923 Nobel laureate whose work moved from Celtic Twilight "
        "lyricism to austere modernist myth and history."
    )
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="Sailing to Byzantium — Stanzas I & II",
        author="W. B. Yeats",
        author_dates="1865–1939",
        date="1927 (book 1928)",
        origin="Ireland",
        tradition="Irish Literary Revival / Modernist",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (The Tower, 1928)",
        copyright_status="public_domain",
        is_excerpt=True,
        editorial_note="First two stanzas (16 of 32 lines) of Yeats's four-stanza meditation on aging and artistic permanence.",
        lines=[
            "That is no country for old men. The young",
            "In one another's arms, birds in the trees",
            "—Those dying generations—at their song,",
            "The salmon-falls, the mackerel-crowded seas,",
            "Fish, flesh, or fowl, commend all summer long",
            "Whatever is begotten, born, and dies.",
            "Caught in that sensual music all neglect",
            "Monuments of unageing intellect.",
            "",
            "An aged man is but a paltry thing,",
            "A tattered coat upon a stick, unless",
            "Soul clap its hands and sing, and louder sing",
            "For every tatter in its mortal dress,",
            "Nor is there singing school but studying",
            "Monuments of its own magnificence;",
            "And therefore I have sailed the seas and come",
            "To the holy city of Byzantium.",
        ],
        bio=yeats_bio,
    )
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="Sailing to Byzantium — Stanzas III & IV",
        author="W. B. Yeats",
        author_dates="1865–1939",
        date="1927 (book 1928)",
        origin="Ireland",
        tradition="Irish Literary Revival / Modernist",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (The Tower, 1928)",
        copyright_status="public_domain",
        is_excerpt=True,
        editorial_note="Closing two stanzas (16 of 32 lines) of 'Sailing to Byzantium' from The Tower (1928).",
        lines=[
            "O sages standing in God's holy fire",
            "As in the gold mosaic of a wall,",
            "Come from the holy fire, perne in a gyre,",
            "And be the singing-masters of my soul.",
            "Consume my heart away; sick with desire",
            "And fastened to a dying animal",
            "It knows not what it is; and gather me",
            "Into the artifice of eternity.",
            "",
            "Once out of nature I shall never take",
            "My bodily form from any natural thing,",
            "But such a form as Grecian goldsmiths make",
            "Of hammered gold and gold enamelling",
            "To keep a drowsy Emperor awake;",
            "Or set upon a golden bough to sing",
            "To lords and ladies of Byzantium",
            "Of what is past, or passing, or to come.",
        ],
        bio=yeats_bio,
    )

    # 3. Edna St. Vincent Millay (+3 -> total 17)
    millay_bio = (
        "Pulitzer Prize–winning American lyric poet and playwright celebrated for witty, rebellious "
        "Jazz Age verse and masterful sonnets."
    )
    ren_lines = extract_prose_poem_paragraphs("Renascence and Other Poems/Renascence")[:18]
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
    gw_lines = extract_prose_poem_paragraphs("Renascence and Other Poems/God's World")
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="God's World",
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
        lines=gw_lines,
        bio=millay_bio,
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

    # 4. Carl Sandburg (+5 from Chicago Poems, 1916)
    sandburg_bio = (
        "Three-time Pulitzer Prize–winning American poet, biographer, and folklorist from Illinois, "
        "celebrated for Whitmanesque free verse capturing industrial Midwest life."
    )
    chi_lines = extract_poem_blocks("Chicago Poems/Chicago")[0][:18]
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="Chicago (Opening)",
        author="Carl Sandburg",
        author_dates="1878–1967",
        date="1914 (book 1916)",
        origin="United States",
        tradition="American Modernism / Chicago Renaissance",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / Chicago Poems, 1916)",
        copyright_status="public_domain",
        lines=chi_lines,
        bio=sandburg_bio,
        is_excerpt=True,
        editorial_note="Opening 18 lines of Sandburg's iconic 1914 civic portrait of industrial Chicago.",
    )
    for page, title in [
        ("Chicago Poems/Fog", "Fog"),
        ("Chicago Poems/At a Window", "At a Window"),
        ("Chicago Poems/Between Two Hills", "Between Two Hills"),
        ("Chicago Poems/All Day Long", "All Day Long"),
    ]:
        blks = extract_poem_blocks(page)
        if blks:
            write_poem_file(
                era_dir="06_early_twentieth_century",
                title=title,
                author="Carl Sandburg",
                author_dates="1878–1967",
                date="1916",
                origin="United States",
                tradition="American Modernism / Chicago Renaissance",
                gender="Male",
                original_language="English",
                translator="",
                source="Public Domain (Wikisource / Chicago Poems, 1916)",
                copyright_status="public_domain",
                lines=blks[0],
                bio=sandburg_bio,
            )

    # 5. Edgar Lee Masters (+4 from Spoon River Anthology, 1915)
    masters_bio = (
        "American poet and lawyer whose Spoon River Anthology (1915) revolutionized modern verse "
        "through stark, candid free-verse epitaphs spoken by small-town Midwestern ghosts."
    )
    for page, title in [
        ("Spoon River Anthology (1915)/Benjamin Pantier", "Benjamin Pantier"),
        ("Spoon River Anthology (1915)/Emily Sparks", "Emily Sparks"),
        ("Spoon River Anthology (1915)/Editor Whedon", "Editor Whedon"),
        ("Spoon River Anthology (1915)/Amanda Barker", "Amanda Barker"),
    ]:
        blks = extract_poem_blocks(page)
        if blks and len([x for x in blks[0] if x]) <= 20:
            write_poem_file(
                era_dir="06_early_twentieth_century",
                title=title,
                author="Edgar Lee Masters",
                author_dates="1868–1950",
                date="1915",
                origin="United States",
                tradition="American Modernism / Midwestern Realism",
                gender="Male",
                original_language="English",
                translator="",
                source="Public Domain (Wikisource / Spoon River Anthology, 1915)",
                copyright_status="public_domain",
                lines=blks[0],
                bio=masters_bio,
            )

    # 6. Hart Crane (+2 in 06)
    crane_bio = (
        "American modernist poet celebrated for visionary, densely metaphorical lyrics and his "
        "1930 epic sequence The Bridge."
    )
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="At Melville's Tomb",
        author="Hart Crane",
        author_dates="1899–1932",
        date="1926",
        origin="United States",
        tradition="American High Modernism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (White Buildings, 1926)",
        copyright_status="public_domain",
        lines=[
            "Often beneath the wave, wide from this ledge",
            "The dice of drowned men's bones he saw bequeath",
            "An embassy. Their numbers as he watched,",
            "Beat on the dusty shore and were obscured.",
            "",
            "And wrecks passed without sound of bells,",
            "The calyx of death's bounty giving back",
            "A scattered chapter, livid hieroglyph,",
            "The portent wound in corridors of shells.",
            "",
            "Then in the circuit calm of one vast coil,",
            "Its lashings charmed and malice reconciled,",
            "Frosted eyes there were that lifted altars;",
            "And silent answers crept across the stars.",
            "",
            "Compass, quadrant and sextant contrive",
            "No farther tides . . . High in the azure steeps",
            "Monody shall not wake the mariner.",
            "This fabulous shadow only the sea keeps.",
        ],
        bio=crane_bio,
    )
    write_poem_file(
        era_dir="06_early_twentieth_century",
        title="To Brooklyn Bridge (Opening)",
        author="Hart Crane",
        author_dates="1899–1932",
        date="1930",
        origin="United States",
        tradition="American High Modernism",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (The Bridge, 1930)",
        copyright_status="public_domain",
        is_excerpt=True,
        editorial_note="Opening two quatrains (8 of 44 lines) of the Proem to Crane's 1930 epic The Bridge.",
        lines=[
            "How many dawns, chill from his rippling rest",
            "The seagull’s wings shall dip and pivot him,",
            "Shedding white rings of tumult, building high",
            "Over the chained bay waters Liberty—",
            "",
            "Then, with inviolate curve, forsake our eyes.",
            "As apparitional as sails that cross",
            "Some page of figures to be filed away;",
            "—Till elevators drop us from our day . . .",
        ],
        bio=crane_bio,
    )


if __name__ == "__main__":
    run()
