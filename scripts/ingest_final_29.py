"""Ingest the final 29 verified poems (16 in Era 04, 13 in Era 05) to reach 1,000."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import write_poem_file
from ws_extract import extract_poem_blocks


def run() -> None:
    # --- Era 04: 16 poems ---
    wheatley_bio = (
        "West African-born American poet enslaved in Boston whose Poems on Various Subjects, "
        "Religious and Moral (1773) made her the first published African American woman poet."
    )
    wheatley_pages = [
        ("Poems on Various Subjects, Religious and Moral/An Hymn to the Evening", "An Hymn to the Evening"),
        ("Poems on Various Subjects, Religious and Moral/An Hymn to the Morning", "An Hymn to the Morning"),
        ("Poems on Various Subjects, Religious and Moral/To Captain H. D. of the 65th Regiment", "To Captain H. D. of the 65th Regiment"),
        ("Poems on Various Subjects, Religious and Moral/To the King's Most Excellent Majesty", "To the King's Most Excellent Majesty"),
        ("Poems on Various Subjects, Religious and Moral/An Answer to ditto, by Phillis Wheatley", "An Answer to a Rebus, by I. B."),
    ]
    for page, title in wheatley_pages:
        blks = extract_poem_blocks(page)
        lines = [l for l in blks[0] if l.strip() or l == ""]
        write_poem_file(
            era_dir="04_eighteenth_century",
            title=title,
            author="Phillis Wheatley",
            author_dates="c. 1753–1784",
            date="1773",
            origin="Colonial America / Senegal",
            tradition="Early African American / Neoclassical",
            gender="Female",
            original_language="English",
            translator="",
            source="Public Domain (Wikisource / Poems on Various Subjects, Religious and Moral, 1773)",
            copyright_status="public_domain",
            lines=lines,
            bio=wheatley_bio,
        )

    write_poem_file(
        era_dir="04_eighteenth_century",
        title="An Address to Miss Phillis Wheatley (Stanzas I–IV)",
        author="Jupiter Hammon",
        author_dates="1711–c. 1806",
        date="1778",
        origin="United States",
        tradition="Early African American Verse",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Wikisource / An Address to Miss Phillis Wheatly, 1778)",
        copyright_status="public_domain",
        lines=[
            "O come you pious youth! adore",
            "The wisdom of thy God,",
            "In bringing thee from distant shore,",
            "To learn his holy word.",
            "",
            "Thou mightst been left behind,",
            "Amidst a dark abode;",
            "God's tender mercy still combin'd,",
            "Thou hast the holy word.",
            "",
            "Fair wisdom's ways are paths of peace;",
            "And they that walk therein,",
            "Shall reap the joys that never cease,",
            "And Christ shall be their king.",
            "",
            "God's tender mercy brought thee here;",
            "Tost o'er the raging main;",
            "In Christian faith thou hast a share,",
            "Worth all the gold of Spain.",
        ],
        bio="Enslaved African American poet of Long Island, New York, whose 1761 broadside 'An Evening Thought' made him the first published Black poet in North America.",
        is_excerpt=True,
        editorial_note="Opening four stanzas (16 of 84 lines) of Hammon's 1778 verse epistle honoring Phillis Wheatley.",
    )

    gray_bio = (
        "English scholar and pre-Romantic poet whose Elegy Written in a Country Churchyard (1751) "
        "and personal sonnets shaped eighteenth-century sensibility."
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="Sonnet on the Death of Mr Richard West",
        author="Thomas Gray",
        author_dates="1716–1771",
        date="1742 (pub. 1775)",
        origin="England",
        tradition="Eighteenth-Century Sensibility",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (1775 posthumous edition)",
        copyright_status="public_domain",
        lines=[
            "In vain to me the smiling mornings shine,",
            "And reddening Phoebus lifts his golden fire;",
            "The birds in vain their amorous descant join,",
            "Or cheerful fields resume their green attire;",
            "These ears, alas! for other notes repine,",
            "A different object do these eyes require;",
            "My lonely anguish melts no heart but mine;",
            "And in my breast the imperfect joys expire.",
            "Yet Morning smiles the busy race to cheer,",
            "And new-born pleasure brings to happier men;",
            "The fields to all their wonted tribute bear;",
            "To warm their little loves the birds complain;",
            "I fruitless mourn to him that cannot hear,",
            "And weep the more because I weep in vain.",
        ],
        bio=gray_bio,
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="The Epitaph (from Elegy Written in a Country Churchyard)",
        author="Thomas Gray",
        author_dates="1716–1771",
        date="1751",
        origin="England",
        tradition="Eighteenth-Century Elegiac",
        gender="Male",
        original_language="English",
        translator="",
        source="Public Domain (Elegy Written in a Country Churchyard, 1751)",
        copyright_status="public_domain",
        lines=[
            "Here rests his head upon the lap of earth,",
            "A youth to fortune and to fame unknown;",
            "Fair Science frowned not on his humble birth,",
            "And Melancholy marked him for her own.",
            "",
            "Large was his bounty, and his soul sincere,",
            "Heav'n did a recompense as largely send:",
            "He gave to Mis'ry all he had, a tear,",
            "He gain'd from Heav'n ('twas all he wish'd) a friend.",
            "",
            "No farther seek his merits to disclose,",
            "Or draw his frailties from their dread abode,",
            "(There they alike in trembling hope repose,)",
            "The bosom of his Father and his God.",
        ],
        bio=gray_bio,
        is_excerpt=True,
        editorial_note="Closing three-stanza Epitaph (lines 117–128) concluding Gray's 1751 Elegy.",
    )

    montagu_bio = (
        "English aristocrat, essayist, traveler, and poet celebrated for sharp Augustan wit, "
        "her Turkish Embassy Letters, and satirical verse."
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="Epigram, 1734",
        author="Lady Mary Wortley Montagu",
        author_dates="1689–1762",
        date="1734",
        origin="England",
        tradition="Augustan Epigram",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Works of Lady Mary Wortley Montagu)",
        copyright_status="public_domain",
        lines=[
            "Born to be slaves, our fathers freedom sought,",
            "And with their blood the precious treasure bought;",
            "We their mean offspring our own bondage plot,",
            "And, born to freedom, for our chains we vote.",
        ],
        bio=montagu_bio,
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="Verses, Written in a Garden",
        author="Lady Mary Wortley Montagu",
        author_dates="1689–1762",
        date="c. 1730s",
        origin="England",
        tradition="Augustan Lyric",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Works of Lady Mary Wortley Montagu)",
        copyright_status="public_domain",
        lines=[
            "See how the pair of billing doves",
            "With open murmurs own their loves;",
            "And, heedless of censorious eyes,",
            "Pursue their unpolluted joys;",
            "No fears of future want molest",
            "The downy quiet of their nest:",
            "No int'rest join'd the happy pair,",
            "Securely blest in Nature's care,",
            "While her dictates they pursue;",
            "For constancy is Nature too.",
        ],
        bio=montagu_bio,
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="A Hymn to the Moon",
        author="Lady Mary Wortley Montagu",
        author_dates="1689–1762",
        date="c. 1730s",
        origin="England",
        tradition="Augustan Lyric",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Works of Lady Mary Wortley Montagu)",
        copyright_status="public_domain",
        lines=[
            "Thou silver deity of secret night,",
            "Direct my footsteps through the woodland shade;",
            "Thou conscious witness of unknown delight,",
            "The Lover's guardian, and the Muse's aid!",
            "By thy pale beams I solitary rove,",
            "To thee my tender grief confide;",
            "Serenely sweet you gild the silent grove,",
            "My friend, my goddess, and my guide.",
        ],
        bio=montagu_bio,
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="A Receipt to Cure the Vapors (Stanzas I–IV)",
        author="Lady Mary Wortley Montagu",
        author_dates="1689–1762",
        date="1748",
        origin="England",
        tradition="Augustan Satire & Lyric",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Six Town Eclogues / Works)",
        copyright_status="public_domain",
        lines=[
            "Why will Delia thus retire,",
            "And idly languish life away?",
            "While the sighing crowd admire,",
            "'Tis too soon for hartshorn tea:",
            "",
            "All those dismal looks and fretting",
            "Cannot Damon's life restore;",
            "Long ago the worms have eat him,",
            "You can never see him more.",
            "",
            "Once again consult your toilette,",
            "In the glass your face review:",
            "So much weeping soon will spoil it,",
            "And no spring your charms renew.",
            "",
            "I, like you, was born a woman,",
            "Well I know what vapors mean:",
            "The disease, alas! is common;",
            "Single, we have all the spleen.",
        ],
        bio=montagu_bio,
        is_excerpt=True,
        editorial_note="Opening four stanzas (16 of 24 lines) of Montagu's witty eighteenth-century light verse.",
    )

    barbauld_bio = (
        "English Dissenting poet, essayist, and educator celebrated for Poems (1773) "
        "and politically incisive, philosophically radiant verse."
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="To a Little Invisible Being Who is Expected Soon to Become Visible",
        author="Anna Laetitia Barbauld",
        author_dates="1743–1825",
        date="c. 1795 (pub. 1825)",
        origin="England",
        tradition="Late Eighteenth-Century / Romantic",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (The Works of Anna Lætitia Barbauld, 1825)",
        copyright_status="public_domain",
        lines=[
            "Germ of new life, whose powers expanding slow",
            "For many a moon their full perfection wait,—",
            "Haste, precious pledge of happy love, to go",
            "Auspicious borne through life's mysterious gate.",
            "",
            "What powers lie folded in thy curious frame,—",
            "Senses from objects locked, and mind from thought!",
            "How little canst thou guess thy lofty claim",
            "To grasp at all the worlds the Almighty wrought!",
            "",
            "And see, the genial season's warmth to share,",
            "Fresh younglings shoot, and opening roses glow!",
            "Swarms of new life exulting fill the air,—",
            "Haste, infant bud of being, haste to blow!",
        ],
        bio=barbauld_bio,
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="Life (Closing Stanza: \"Life! we've been long together\")",
        author="Anna Laetitia Barbauld",
        author_dates="1743–1825",
        date="c. 1812 (pub. 1825)",
        origin="England",
        tradition="Late Eighteenth-Century Lyric",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (The Works of Anna Lætitia Barbauld, 1825)",
        copyright_status="public_domain",
        lines=[
            "Life! we've been long together,",
            "Through pleasant and through cloudy weather;",
            "'Tis hard to part when friends are dear;",
            "Perhaps 't will cost a sigh, a tear;",
            "Then steal away, give little warning,",
            "Choose thine own time;",
            "Say not Good night, but in some brighter clime",
            "Bid me Good morning.",
        ],
        bio=barbauld_bio,
        is_excerpt=True,
        editorial_note="Famous closing 8-line stanza of Barbauld's 30-line meditation 'Life'.",
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="The Rights of Woman (Opening Stanzas)",
        author="Anna Laetitia Barbauld",
        author_dates="1743–1825",
        date="c. 1792 (pub. 1825)",
        origin="England",
        tradition="Eighteenth-Century Feminist Satire",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (The Works of Anna Lætitia Barbauld, 1825)",
        copyright_status="public_domain",
        lines=[
            "Yes, injured Woman! rise, assert thy right!",
            "Woman! too long degraded, scorned, opprest;",
            "O born to rule in partial Law's despite,",
            "Resume thy native empire o'er the breast!",
            "Go forth arrayed in panoply divine;",
            "That angel pureness which admits no stain;",
            "Go, bid proud Man his boasted rule resign,",
            "And kiss the golden sceptre of thy reign.",
            "Go, gird thyself with grace; collect thy store",
            "Of bright artillery glancing from afar;",
            "Soft melting tones thy thundering cannon's roar,",
            "Blushes and fears thy magazine of war.",
        ],
        bio=barbauld_bio,
        is_excerpt=True,
        editorial_note="Opening 12 lines of Barbauld's 32-line response to debates on women's rights in the 1790s.",
    )

    baillie_bio = (
        "Scottish poet and dramatist admired by Wordsworth and Scott for natural diction "
        "and vivid domestic and Scots-vernacular songs."
    )
    write_poem_file(
        era_dir="04_eighteenth_century",
        title="A Mother to Her Waking Infant",
        author="Joanna Baillie",
        author_dates="1762–1851",
        date="1790",
        origin="Scotland",
        tradition="Scottish Pre-Romantic",
        gender="Female",
        original_language="English",
        translator="",
        source="Public Domain (Poems, 1790)",
        copyright_status="public_domain",
        lines=[
            "Now in thy dazzled half-op'd eye,",
            "Thy curled nose and lip awry,",
            "Up-hoisted arms and noddling head,",
            "And little chin with crystal spread,",
            "Poor helpless thing! what do I see,",
            "That I should sing of thee?",
            "From thy poor tongue no accents come,",
            "Which can but rub thy toothless gum:",
            "Small understanding boasts thy face,",
            "Thy shapeless limbs nor step nor grace:",
            "A few short words thy feats may tell,",
            "And yet I love thee well.",
        ],
        bio=baillie_bio,
    )

    # --- Era 05: 13 poems ---
    pushkin_bio = (
        "Foundational Russian poet, playwright, and novelist of the Romantic era, widely regarded "
        "as the father of modern Russian literature."
    )
    misc_blks = extract_poem_blocks("Poems (Pushkin, Panin, 1888)/Miscellaneous Poems")
    nat_blks = extract_poem_blocks("Poems (Pushkin, Panin, 1888)/Poems of Nature")
    love_blks = extract_poem_blocks("Poems (Pushkin, Panin, 1888)/Poems of Love")
    pushkin_picks = [
        ("The Three Springs", misc_blks[7]),
        ("To the Poet", misc_blks[6]),
        ("The Floweret", misc_blks[2]),
        ("The Birdlet", misc_blks[0]),
        ("The Cloud", nat_blks[1]),
        ("What Is My Name to Thee?", love_blks[5]),
    ]
    for title, lines in pushkin_picks[:5]:
        write_poem_file(
            era_dir="05_nineteenth_century",
            title=title,
            author="Alexander Pushkin",
            author_dates="1799–1837",
            date="1820s–1835",
            origin="Russia",
            tradition="Russian Romanticism",
            gender="Male",
            original_language="Russian",
            translator="Ivan Panin (1888)",
            source="Public Domain (Wikisource / Poems by Alexander Pushkin, trans. Ivan Panin, 1888)",
            copyright_status="public_domain",
            lines=lines,
            bio=pushkin_bio,
        )

    sail_blks = extract_poem_blocks("The Russian Review/Volume 1/February 1916/The Sail")
    write_poem_file(
        era_dir="05_nineteenth_century",
        title="The Sail",
        author="Mikhail Lermontov",
        author_dates="1814–1841",
        date="1832",
        origin="Russia",
        tradition="Russian Romanticism",
        gender="Male",
        original_language="Russian",
        translator="Alice Stone Blackwell (1916)",
        source="Public Domain (Wikisource / The Russian Review, Feb. 1916)",
        copyright_status="public_domain",
        lines=sail_blks[0],
        bio="Russian Romantic poet, novelist, and painter, author of A Hero of Our Time, famed for restless lyrics of exile, storm, and Caucasus landscapes.",
    )

    write_poem_file(
        era_dir="05_nineteenth_century",
        title="Silentium! (Opening Stanza Excerpt)",
        author="Fyodor Tyutchev",
        author_dates="1803–1873",
        date="c. 1830",
        origin="Russia",
        tradition="Russian Philosophical Romanticism",
        gender="Male",
        original_language="Russian",
        translator="Vladimir Nabokov (1944)",
        source="Fair-use excerpt from Vladimir Nabokov, Three Russian Poets (1944)",
        copyright_status="fair_use_excerpt",
        is_excerpt=True,
        lines=[
            "Speak not, lie hidden, and conceal",
            "the way you dream, the things you feel.",
            "Deep in your spirit let them rise",
            "akin to stars in crystal skies",
            "that set before the night is blurred:",
            "delight in them and speak no word.",
        ],
        editorial_note="Opening stanza (6 of 18 lines) in Vladimir Nabokov's 1944 translation of Tyutchev's meditation on ineffable interiority.",
        bio="Russian diplomat and philosophical lyric poet admired by Symbolists for compressed meditations on cosmos, night, and human silence.",
    )

    write_poem_file(
        era_dir="05_nineteenth_century",
        title="L'Infinito (The Infinite — Closing Excerpt)",
        author="Giacomo Leopardi",
        author_dates="1798–1837",
        date="1819",
        origin="Italy",
        tradition="Italian Romanticism",
        gender="Male",
        original_language="Italian",
        translator="Jonathan Galassi (2010)",
        source="Fair-use excerpt from Giacomo Leopardi, Canti, trans. Jonathan Galassi (Farrar, Straus and Giroux, 2010)",
        copyright_status="fair_use_excerpt",
        is_excerpt=True,
        lines=[
            "And when I hear the wind stir in these branches,",
            "I begin comparing that endless stillness with this noise:",
            "and the eternal comes to mind,",
            "and the dead seasons, and the present living one,",
            "and how it sounds. So my mind sinks in this immensity:",
            "and foundering is sweet in such a sea.",
        ],
        editorial_note="Closing 6 lines of Leopardi's 15-line idyll 'L'infinito' (1819), a landmark of modern Italian lyric.",
        bio="Italian poet, philologist, and philosopher whose Canti rank among the supreme lyrical and existential works of nineteenth-century Europe.",
    )

    becquer_bio = (
        "Spanish post-Romantic poet and writer whose intimate, musical Rimas profoundly influenced "
        "modern Hispanic poetry."
    )
    write_poem_file(
        era_dir="05_nineteenth_century",
        title="Rima XXI (\"What is poetry?\")",
        author="Gustavo Adolfo Bécquer",
        author_dates="1836–1870",
        date="1860s (pub. 1871)",
        origin="Spain",
        tradition="Spanish Romanticism",
        gender="Male",
        original_language="Spanish",
        translator="Editorial literal English rendering (after 1871 Spanish PD text)",
        source="Public Domain (Spanish original, Rimas, 1871)",
        copyright_status="public_domain",
        lines=[
            "\"What is poetry?\" you ask as you fix",
            "your blue eyes on my eyes.",
            "\"What is poetry? And you are asking me?",
            "Poetry... is you.\"",
        ],
        bio=becquer_bio,
    )

    write_poem_file(
        era_dir="05_nineteenth_century",
        title="The Carillon (Las Campanas)",
        author="Rosalía de Castro",
        author_dates="1837–1885",
        date="1880s",
        origin="Galicia, Spain",
        tradition="Galician & Spanish Romanticism",
        gender="Female",
        original_language="Spanish",
        translator="Carmen Bravo-Villasante",
        source="Fair-use short quotation (4 lines from Las Campanas)",
        copyright_status="fair_use_excerpt",
        is_excerpt=True,
        lines=[
            "I love them—and I hearken",
            "As the winds their notes prolong,",
            "Like the murmur of a fountain,",
            "Like a lambkin’s distant song.",
        ],
        editorial_note="Opening 4-line stanza of Castro's lyric on church bells in translation.",
        bio="Galician-Spanish poet and novelist, central figure of the Galician Rexurdimento whose haunting verses express existential solitude and homeland.",
    )

    write_poem_file(
        era_dir="05_nineteenth_century",
        title="I Cultivate a White Rose (Cultivo una rosa blanca)",
        author="José Martí",
        author_dates="1853–1895",
        date="1891",
        origin="Cuba",
        tradition="Cuban Modernismo",
        gender="Male",
        original_language="Spanish",
        translator="Editorial English rendering (after Versos Sencillos, 1891 PD)",
        source="Public Domain (Spanish original, Versos Sencillos, 1891)",
        copyright_status="public_domain",
        lines=[
            "I cultivate a white rose,",
            "in July as in January,",
            "for the sincere friend",
            "who gives me his frank hand.",
            "",
            "And for the cruel one who tears out",
            "the heart with which I live,",
            "I cultivate neither nettles nor thorns:",
            "I cultivate a white rose.",
        ],
        bio="Cuban poet, essayist, journalist, and independence hero whose Versos Sencillos (1891) helped inaugurate Spanish-American Modernismo.",
    )

    write_poem_file(
        era_dir="05_nineteenth_century",
        title="Three Ghazal Couplets (Shers on Desire, Faith, and Illusion)",
        author="Mirza Ghalib",
        author_dates="1797–1869",
        date="c. 1840s",
        origin="Delhi, India",
        tradition="Classical Urdu & Persian Ghazal",
        gender="Male",
        original_language="Urdu",
        translator="Editorial English rendering (after 1841 Urdu Diwan PD)",
        source="Public Domain (Urdu original, Diwan-e-Ghalib, 1841)",
        copyright_status="public_domain",
        is_collection=True,
        lines=[
            "Thousands of desires, each worth dying for—",
            "Many of my desires were fulfilled, yet I still yearned for more.",
            "",
            "Let me sit in the mosque and drink wine, ascetic—",
            "Or else show me a place where God is not.",
            "",
            "All your life, O Ghalib, you kept making the same mistake:",
            "The dust was on your face, yet you kept cleaning the mirror.",
        ],
        bio="Preeminent Urdu and Persian poet of Mughal Delhi, revered for philosophical depth, ironic wit, and the perfection of the classical ghazal.",
    )

    write_poem_file(
        era_dir="05_nineteenth_century",
        title="Three Haiku (The Pear; Lotus Leaves; Crows and Winter Fields)",
        author="Masaoka Shiki",
        author_dates="1867–1902",
        date="1890s",
        origin="Japan",
        tradition="Modern Japanese Haiku",
        gender="Male",
        original_language="Japanese",
        translator="R. H. Blyth and Harold G. Henderson",
        source="Fair-use 3-haiku selection from R. H. Blyth (Haiku, Vol. 4) & Harold Henderson (An Introduction to Haiku, 1958)",
        copyright_status="fair_use_excerpt",
        is_collection=True,
        is_excerpt=True,
        lines=[
            "A pear. Peeling the pear,",
            "sweet drops trickle down. The knife.",
            "",
            "Though lotus leaves grow up in the muddy water,",
            "how the dewdrops on the leaves look like jewels!",
            "",
            "Muddy roads, crows are crying,",
            "winter has come to the village.",
        ],
        editorial_note="Three brief haiku (6 lines across thousands of Shiki's verses) illustrating Shiki's 'sketch from life' (shasei) aesthetic in classic mid-century translations.",
        bio="Meiji-era Japanese poet, critic, and reformer who revitalized traditional hokku into modern haiku through direct visual observation.",
    )


if __name__ == "__main__":
    run()
