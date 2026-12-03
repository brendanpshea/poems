"""Curated ingestion of verified public-domain poems from PoetryDB."""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import fetch_json, write_poem_file

CACHE_BIOS = Path("c:/Github/poems/.cache/pdb_wiki_bios.json")

# Format: pdb_author_name: (display_name, era_dir, limit, dates, origin, tradition, gender, approx_date, preferred_titles, bio)
CURATION: dict[str, tuple] = {
    # --- 03_early_modern (target ~76) ---
    "William Shakespeare": (
        "William Shakespeare", "03_early_modern", 18, "1564–1616", "England",
        "English Renaissance", "Male", "1590s–1611",
        ["Sonnet 18", "Sonnet 29", "Sonnet 30", "Sonnet 55", "Sonnet 60", "Sonnet 64", "Sonnet 65", "Sonnet 71", "Sonnet 73", "Sonnet 94", "Sonnet 106", "Sonnet 116", "Sonnet 129", "Sonnet 130", "Sonnet 138", "Sonnet 144", "Sonnet 146", "Blow, Blow, Thou Winter Wind", "Under the Greenwood Tree", "Winter", "Spring"],
        "English playwright, poet, and actor of Stratford-upon-Avon and London, widely regarded as the preeminent dramatist and sonneteer in the English language."
    ),
    "John Donne": (
        "John Donne", "03_early_modern", 10, "1572–1631", "England",
        "English Metaphysical", "Male", "c. 1609–1623",
        ["Death Be Not Proud", "At the Round Earth's Imagined Corners", "Thou Hast Made Me", "Oh My Black Soul", "This Is My Play's Last Scene", "What If This Present", "Since She Whom I Loved", "A Hymn: To God the Father", "Woman's Constancy", "Show me, dear Christ"],
        "English poet, satirist, and Dean of St Paul's Cathedral, celebrated as the foremost figure of Metaphysical poetry for his intricate wit and spiritual intensity."
    ),
    "George Herbert": (
        "George Herbert", "03_early_modern", 7, "1593–1633", "Wales / England",
        "English Metaphysical", "Male", "1633",
        ["Easter Wings", "Prayer", "Life", "Easter", "Church Music", "H. Baptism", "Nature"],
        "Welsh-born English poet, orator, and Anglican priest whose posthumous collection The Temple (1633) exemplifies devotional Metaphysical lyric."
    ),
    "Robert Herrick": (
        "Robert Herrick", "03_early_modern", 8, "1591–1674", "England",
        "Cavalier Poetry", "Male", "1648",
        ["To the Water-Nymphs", "The Succession of the Four Sweet Months", "The Primrose", "To Music", "Grace for a Child", "Upon Roses", "How Springs Came First", "Delight in Disorder", "To the Virgins"],
        "English Cavalier lyric poet and Anglican cleric whose Hesperides (1648) is renowned for musicality, pastoral wit, and carpe diem verse."
    ),
    "Sir Philip Sidney": (
        "Sir Philip Sidney", "03_early_modern", 5, "1554–1586", "England",
        "English Renaissance", "Male", "c. 1582",
        [],
        "Elizabethan courtier, soldier, scholar, and poet whose sonnet sequence Astrophil and Stella helped ignite the English Renaissance sonnet tradition."
    ),
    "Edmund Spenser": (
        "Edmund Spenser", "03_early_modern", 5, "1552–1599", "England",
        "English Renaissance", "Male", "1595",
        [],
        "English Renaissance poet best known for The Faerie Queene and his Amoretti sonnet sequence celebrating courtship and spiritual beauty."
    ),
    "Michael Drayton": (
        "Michael Drayton", "03_early_modern", 4, "1563–1631", "England",
        "English Renaissance", "Male", "1594–1619",
        [],
        "English Elizabethan and Jacobean poet whose Idea sonnet sequence and historical verses spanned five decades."
    ),
    "Ben Jonson": (
        "Ben Jonson", "03_early_modern", 4, "1572–1637", "England",
        "English Renaissance / Cavalier", "Male", "1616",
        [],
        "English playwright and poet, contemporary of Shakespeare and intellectual leader of the Cavalier 'Tribe of Ben,' noted for classical restraint and epigrammatic grace."
    ),
    "John Milton": (
        "John Milton", "03_early_modern", 4, "1608–1674", "England",
        "English Seventeenth-Century", "Male", "1630s–1658",
        ["How Soon Hath Time", "On His Deceased Wife", "Song on May Morning", "On the Religious Memory"],
        "English poet and polemicist, author of Paradise Lost, whose sonnets transformed the Italian form into an instrument of political and personal meditation."
    ),
    "Sir Thomas Wyatt": (
        "Sir Thomas Wyatt", "03_early_modern", 3, "1503–1542", "England",
        "Tudor Lyric", "Male", "c. 1530s",
        [],
        "Tudor diplomat and poet credited with introducing the Petrarchan sonnet and Italian lyric forms into English verse."
    ),
    "Sir Walter Raleigh": (
        "Sir Walter Raleigh", "03_early_modern", 2, "c. 1552–1618", "England",
        "Elizabethan Lyric", "Male", "c. 1590s",
        [],
        "Elizabethan explorer, courtier, and poet whose sparse, disillusioned lyrics probe mortality, vanity, and the passing of youth."
    ),
    "Richard Crashaw": (
        "Richard Crashaw", "03_early_modern", 2, "c. 1613–1649", "England",
        "English Metaphysical / Baroque", "Male", "1646",
        [],
        "English Metaphysical poet and Roman Catholic convert celebrated for ecstatic, Baroque religious imagery."
    ),
    "Anne Bradstreet": (
        "Anne Bradstreet", "03_early_modern", 2, "1612–1672", "Colonial America",
        "Early American Puritan", "Female", "c. 1650–1678",
        [],
        "English-born colonial poet who became the first published poet of North America, writing intimate domestic and spiritual lyrics."
    ),
    "Katherine Philips": (
        "Katherine Philips", "03_early_modern", 1, "1632–1664", "Wales / England",
        "Restoration Lyric", "Female", "1664",
        [],
        "Anglo-Welsh poet known as 'the Matchless Orinda,' admired by contemporaries for her poems on female friendship and Cavalier royalism."
    ),
    "Anne Killigrew": (
        "Anne Killigrew", "03_early_modern", 2, "1660–1685", "England",
        "Restoration Lyric", "Female", "1686",
        [],
        "English Restoration poet and painter praised by John Dryden for her lyric grace before her death from smallpox at twenty-five."
    ),
    "Henry Vaughan": (
        "Henry Vaughan", "03_early_modern", 1, "1621–1695", "Wales",
        "Welsh Metaphysical", "Male", "1650",
        [],
        "Welsh-born Metaphysical poet and physician whose Silex Scintillans explores mystical light, childhood memory, and nature."
    ),
    "John Wilmot": (
        "John Wilmot, Earl of Rochester", "03_early_modern", 1, "1647–1680", "England",
        "Restoration Satire & Lyric", "Male", "c. 1670s",
        [],
        "English Restoration courtier, satirist, and lyricist known for sharp philosophical wit and skeptical verse."
    ),
    "John Dryden": (
        "John Dryden", "03_early_modern", 1, "1631–1700", "England",
        "Restoration Neoclassical", "Male", "1680s",
        [],
        "England's first official Poet Laureate, whose satires, odes, and translations shaped Neoclassical English prosody."
    ),
    # Total 03_early_modern PDB = 76!

    # --- 04_eighteenth_century (target ~65) ---
    "William Blake": (
        "William Blake", "04_eighteenth_century", 16, "1757–1827", "England",
        "Pre-Romantic Visionary", "Male", "1789–1794",
        ["London", "A Poison Tree", "The Lamb", "The Garden of Love", "The Chimney Sweeper", "The Clod and the Pebble", "The Fly", "Holy Thursday", "Songs of Innocence: Introduction", "Songs of Experience: Introduction", "My Pretty Rose Tree", "The Lily", "Nurse's Song", "The Little Boy Lost", "The Little Boy Found", "The Angel"],
        "English visionary poet, painter, and printmaker whose illuminated Songs of Innocence and of Experience fuse lyric simplicity with radical prophetic critique."
    ),
    "Robert Burns": (
        "Robert Burns", "04_eighteenth_century", 12, "1759–1796", "Scotland",
        "Scottish Lyric & Song", "Male", "1786–1796",
        ["Farewell to the Highlands", "Ye Jacobites by Name", "The Winter it is Past", "Thine am I", "Health in Water", "A Prayer in the Prospect of Death", "Sonnet on the Author’s Birthday", "The Flowery banks of Cree", "Lines to an Old Sweetheart", "Ah, woe is me"],
        "Scotland's national poet, whose Scots and English songs drew on folk melody to celebrate love, egalitarianism, and rural life."
    ),
    "Alexander Pope": (
        "Alexander Pope", "04_eighteenth_century", 6, "1688–1744", "England",
        "Augustan Neoclassical", "Male", "1710s–1740s",
        [],
        "Preeminent English poet and satirist of the Enlightenment, master of the heroic couplet, epigram, and Horatian verse."
    ),
    "Anne Kingsmill Finch": (
        "Anne Finch, Countess of Winchilsea", "04_eighteenth_century", 6, "1661–1720", "England",
        "Augustan Lyric", "Female", "1713",
        [],
        "English poet and courtier whose Miscellany Poems on Several Occasions (1713) offered pioneering nature lyrics and reflections on women's authorship."
    ),
    "Robinson": (
        "Mary Robinson", "04_eighteenth_century", 6, "1757–1800", "England",
        "Late Eighteenth-Century Lyric", "Female", "1790s",
        [],
        "English poet, novelist, and actress dubbed 'the English Sappho,' celebrated for her innovative sonnet sequence Sappho and Phaon (1796)."
    ),
    "Isaac Watts": (
        "Isaac Watts", "04_eighteenth_century", 4, "1674–1748", "England",
        "English Hymnody", "Male", "1707–1719",
        [],
        "English Nonconformist minister and prolific hymnwriter who modernized English sacred lyric."
    ),
    "Charlotte Smith": (
        "Charlotte Smith", "04_eighteenth_century", 3, "1749–1806", "England",
        "Sensibility & Early Romantic", "Female", "1784",
        [],
        "English poet and novelist whose Elegiac Sonnets (1784) helped revive the English sonnet and shaped the Romantic movement."
    ),
    "Jonathan Swift": (
        "Jonathan Swift", "04_eighteenth_century", 2, "1667–1745", "Ireland",
        "Anglo-Irish Augustan", "Male", "1720s",
        [],
        "Anglo-Irish satirist, essayist, and poet, Dean of St Patrick's Cathedral, famous for Gulliver's Travels and sharp, colloquial octosyllabic verse."
    ),
    "Thomas Chatterton": (
        "Thomas Chatterton", "04_eighteenth_century", 2, "1752–1770", "England",
        "Pre-Romantic", "Male", "1768–1770",
        [],
        "English prodigy whose medievalist pseudo-archaic poems and tragic death at seventeen made him an enduring Romantic touchstone."
    ),
    "William Cowper": (
        "William Cowper", "04_eighteenth_century", 2, "1731–1800", "England",
        "Pre-Romantic & Hymnody", "Male", "1779–1790s",
        [],
        "English poet and hymnwriter whose conversational nature verse and intimate struggles with melancholy bridged Augustan and Romantic sensibility."
    ),
    "Philip Freneau": (
        "Philip Freneau", "04_eighteenth_century", 2, "1752–1832", "United States",
        "Early American", "Male", "1780s–1790s",
        [],
        "American poet, editor, and 'Poet of the American Revolution,' noted for both political satire and early American nature lyrics."
    ),
    "Samuel Johnson": (
        "Samuel Johnson", "04_eighteenth_century", 1, "1709–1784", "England",
        "Augustan", "Male", "1740s–1780s",
        [],
        "English lexicographer, essayist, critic, and poet whose moral gravity defined mid-eighteenth-century English letters."
    ),
    "Oliver Goldsmith": (
        "Oliver Goldsmith", "04_eighteenth_century", 1, "1728–1774", "Ireland / England",
        "Anglo-Irish Augustan", "Male", "1760s",
        [],
        "Anglo-Irish novelist, playwright, and poet remembered for The Deserted Village, She Stoops to Conquer, and lyric brevity."
    ),
    "Thomas Warton": (
        "Thomas Warton", "04_eighteenth_century", 1, "1728–1790", "England",
        "Pre-Romantic", "Male", "1777",
        [],
        "English literary historian, Poet Laureate, and sonneteer whose medieval and nature poems heralded Romanticism."
    ),
    "William Lisle Bowles": (
        "William Lisle Bowles", "04_eighteenth_century", 1, "1762–1850", "England",
        "Pre-Romantic", "Male", "1789",
        [],
        "English cleric and poet whose Fourteen Sonnets (1789) deeply influenced the young Coleridge and Wordsworth."
    ),
    # Total 04_eighteenth_century PDB = 65!

    # --- 05_nineteenth_century (target ~178) ---
    "Emily Dickinson": (
        "Emily Dickinson", "05_nineteenth_century", 20, "1830–1886", "United States",
        "American Lyric", "Female", "c. 1858–1865",
        ["I'm nobody", "I heard a fly buzz", "Success is counted sweetest", "The soul selects", "Much madness is divinest sense", "I taste a liquor never brewed", "A wounded deer leaps highest", "Pain has an element of blank", "He ate and drank the precious words", "I had no time to hate", "When night is almost done", "To fight aloud is very brave", "If I can stop one heart", "The heart asks pleasure first", "Our share of night to bear", "Whether my bark went down", "A Bird came down the Walk", "Because I could not stop for Death", "Hope is the thing with feathers", "Tell all the Truth"],
        "Reclusive Amherst poet whose slant-rhymed, compressed lyrics transformed American poetry after their posthumous publication."
    ),
    "Percy Bysshe Shelley": (
        "Percy Bysshe Shelley", "05_nineteenth_century", 12, "1792–1822", "England",
        "English Romantic", "Male", "1816–1822",
        ["Ozymandias", "Music, When Soft Voices Die", "A Widow Bird", "One Word Is Too Often Profaned", "Song to the Men of England", "Time", "Mutability", "Love's Philosophy", "A Dirge", "To Night", "England in 1819"],
        "Major English Romantic poet known for radical political vision, lyrical intensity, and philosophical idealism."
    ),
    "Walt Whitman": (
        "Walt Whitman", "05_nineteenth_century", 13, "1819–1892", "United States",
        "American Transcendentalist / Free Verse", "Male", "1855–1881",
        ["I Hear America Singing", "When I Heard the Learn", "Noiseless Patient Spider", "Cavalry Crossing a Ford", "Look Down, Fair Moon", "On the Beach at Night", "This Moment, Yearning", "That Music Always Round Me", "Out of the Rolling Ocean", "I Dream’d in a Dream", "Full of Life, Now", "Whispers of Heavenly Death", "The Ship Starting"],
        "American poet, essayist, and journalist whose Leaves of Grass pioneered free verse in celebration of democracy, the body, and the cosmos."
    ),
    "Elizabeth Barrett Browning": (
        "Elizabeth Barrett Browning", "05_nineteenth_century", 11, "1806–1861", "England",
        "Victorian Lyric", "Female", "1850",
        ["Sonnet 44", "Sonnet 21", "Sonnet 22", "Sonnet 16", "Sonnet 12", "Sonnet 33", "Sonnet 38", "Sonnet 40", "Sonnet 07", "Pain in Pleasure", "Patience Taught by Nature"],
        "Victorian English poet celebrated across Britain and America for Sonnets from the Portuguese and politically engaged verse."
    ),
    "Gerard Manley Hopkins": (
        "Gerard Manley Hopkins", "05_nineteenth_century", 11, "1844–1889", "England",
        "Victorian / Sprung Rhythm", "Male", "1877–1889",
        ["Pied Beauty", "Spring and Fall", "Heaven--Haven", "The Starlight Night", "The Sea and the Skylark", "I Wake and Feel", "Spring", "To What Serves Mortal Beauty", "Peace", "The Soldier", "Moonrise"],
        "English Jesuit priest and poet whose posthumously published 'sprung rhythm' and 'inscape' imagery anticipated twentieth-century modernism."
    ),
    "George Gordon, Lord Byron": (
        "Lord Byron", "05_nineteenth_century", 9, "1788–1824", "England / Scotland",
        "English Romantic", "Male", "1810s–1824",
        ["She Walks in Beauty", "So We'll Go No More", "When We Two Parted", "There Be None of Beauty's Daughters", "Remember Thee", "Sun of the Sleepless", "Maid of Athens", "Youth and Age", "Epitaph to a Dog"],
        "Flamboyant British Romantic poet and satirist whose brooding lyric persona and Mediterranean travels electrified nineteenth-century Europe."
    ),
    "John Clare": (
        "John Clare", "05_nineteenth_century", 9, "1793–1864", "England",
        "English Romantic / Pastoral", "Male", "1820s–1840s",
        ["I Am", "First Love", "Secret Love", "Clock-a-Clay", "The Peasant Poet", "Little Trotty Wagtail", "Emmonsails Heath", "Winter", "Badger"],
        "Northamptonshire agricultural laborer turned poet, revered for unflinching, intimate observation of English rural ecology and personal alienation."
    ),
    "Lord Alfred Tennyson": (
        "Alfred, Lord Tennyson", "05_nineteenth_century", 9, "1809–1892", "England",
        "Victorian Lyric", "Male", "1830s–1889",
        ["The Eagle", "Crossing the Bar", "Break, Break, Break", "Tears, Idle Tears", "Now Sleeps the Crimson Petal", "Flower in the Crannied Wall", "The Kraken", "Come Down, O Maid", "Sweet and Low"],
        "Victorian Poet Laureate of the United Kingdom, acclaimed for musical prosody, elegiac depth, and Arthurian mythmaking."
    ),
    "John Keats": (
        "John Keats", "05_nineteenth_century", 8, "1795–1821", "England",
        "English Romantic", "Male", "1816–1819",
        ["Chapman's Homer", "Bright Star", "To Homer", "To My Brothers", "Written on a Summer Evening", "To My Brother George", "Happy Is England", "To a Friend Who Sent Me Some Roses"],
        "Second-generation English Romantic poet whose odes, sonnets, and letters achieved extraordinary sensory richness before his death at twenty-five."
    ),
    "Robert Browning": (
        "Robert Browning", "05_nineteenth_century", 7, "1812–1889", "England",
        "Victorian Dramatic Monologue", "Male", "1840s–1880s",
        ["Meeting at Night", "Parting at Morning", "My Star", "Prospice", "Memorabilia", "Summum Bonum", "Incident of the French Camp"],
        "Victorian English poet famous for dramatic monologues, psychological portraiture, and condensed lyric intensity."
    ),
    "Edgar Allan Poe": (
        "Edgar Allan Poe", "05_nineteenth_century", 8, "1809–1849", "United States",
        "American Romantic / Gothic", "Male", "1827–1849",
        ["To Helen", "Sonnet: To Science", "Silence", "To My Mother", "To Zante", "Hymn", "A Dream", "To the River"],
        "American writer, poet, and critic whose musical, melancholic lyrics and Gothic aesthetics deeply shaped French Symbolism."
    ),
    "Stephen Crane": (
        "Stephen Crane", "05_nineteenth_century", 8, "1871–1900", "United States",
        "American Realism / Proto-Modernism", "Male", "1895–1899",
        [],
        "American novelist and poet whose terse, ironic free-verse parables in The Black Riders (1895) foreshadowed twentieth-century Imagism."
    ),
    "Samuel Coleridge": (
        "Samuel Taylor Coleridge", "05_nineteenth_century", 5, "1772–1834", "England",
        "English Romantic", "Male", "1790s–1820s",
        [],
        "English poet, critic, and philosopher who co-founded the Romantic Movement with William Wordsworth in Lyrical Ballads (1798)."
    ),
    "Emily Bronte": (
        "Emily Brontë", "05_nineteenth_century", 6, "1818–1848", "England",
        "Victorian / Romantic", "Female", "1846",
        [],
        "English novelist and poet, author of Wuthering Heights, whose austere, passionate Gondal and philosophical lyrics endure as masterpieces of nineteenth-century verse."
    ),
    "Amy Levy": (
        "Amy Levy", "05_nineteenth_century", 6, "1861–1889", "England",
        "Victorian / Anglo-Jewish", "Female", "1880s",
        [],
        "Anglo-Jewish poet, novelist, and essayist, one of the first Jewish women at Cambridge, noted for urban London lyrics and feminist insight."
    ),
    "Helen Hunt Jackson": (
        "Helen Hunt Jackson", "05_nineteenth_century", 5, "1830–1885", "United States",
        "American Nineteenth-Century", "Female", "1870s–1880s",
        [],
        "American poet, novelist, and activist for Indigenous rights, championed as a lyricist by her Amherst contemporary Emily Dickinson."
    ),
    "Henry Wadsworth Longfellow": (
        "Henry Wadsworth Longfellow", "05_nineteenth_century", 5, "1807–1882", "United States",
        "American Fireside Poets", "Male", "1840s–1880s",
        [],
        "Beloved nineteenth-century American poet and Harvard scholar known for lyrical ballads, sonnets, and translations."
    ),
    "Robert Louis Stevenson": (
        "Robert Louis Stevenson", "05_nineteenth_century", 5, "1850–1894", "Scotland",
        "Scottish Victorian", "Male", "1885–1895",
        [],
        "Scottish novelist, travel writer, and poet whose A Child's Garden of Verses (1885) and Songs of Travel are prized for clarity and cadence."
    ),
    "Christina Rossetti": (
        "Christina Rossetti", "05_nineteenth_century", 4, "1830–1894", "England",
        "Victorian / Pre-Raphaelite", "Female", "1862–1881",
        [],
        "English devotional, romantic, and children's poet associated with the Pre-Raphaelite circle, acclaimed for lyric purity and formal mastery."
    ),
    "Paul Laurence Dunbar": (
        "Paul Laurence Dunbar", "05_nineteenth_century", 4, "1872–1906", "United States",
        "African American Literature", "Male", "1893–1905",
        [],
        "Trailblazing African American poet and novelist of the late nineteenth century, renowned for both standard English lyrics and dialect verse."
    ),
    "Emma Lazarus": (
        "Emma Lazarus", "05_nineteenth_century", 4, "1849–1887", "United States",
        "American Jewish Lyric", "Female", "1880s",
        [],
        "American Jewish poet, translator, and activist whose sonnet 'The New Colossus' (1883) is inscribed on the Statue of Liberty."
    ),
    "Anne Bronte": (
        "Anne Brontë", "05_nineteenth_century", 3, "1820–1849", "England",
        "Victorian Lyric", "Female", "1846",
        [],
        "English novelist and poet, youngest of the Brontë sisters, whose lyrics combine quiet religious faith with unvarnished emotional honesty."
    ),
    "Charlotte Bronte": (
        "Charlotte Brontë", "05_nineteenth_century", 1, "1816–1855", "England",
        "Victorian Lyric", "Female", "1846",
        [],
        "English novelist and poet, author of Jane Eyre, who initiated the publication of Poems by Currer, Ellis, and Acton Bell (1846)."
    ),
    "Mary Elizabeth Coleridge": (
        "Mary Elizabeth Coleridge", "05_nineteenth_century", 3, "1861–1907", "England",
        "Late Victorian Lyric", "Female", "1896",
        [],
        "English poet and novelist, great-niece of Samuel Taylor Coleridge, admired for uncanny, compressed lyric miniatures."
    ),
    "Algernon Charles Swinburne": (
        "Algernon Charles Swinburne", "05_nineteenth_century", 3, "1837–1909", "England",
        "Victorian / Pre-Raphaelite", "Male", "1866–1890s",
        [],
        "English poet and critic associated with the Pre-Raphaelites, celebrated for virtuosic rhythm and decadent lyricism."
    ),
    "George Meredith": (
        "George Meredith", "05_nineteenth_century", 3, "1828–1909", "England",
        "Victorian Lyric", "Male", "1862",
        [],
        "English Victorian novelist and poet best known in verse for Modern Love (1862), a sequence of sixteen-line sonnets anatomizing a failing marriage."
    ),
    "Walter Savage Landor": (
        "Walter Savage Landor", "05_nineteenth_century", 3, "1775–1864", "England",
        "Romantic / Classical Epigram", "Male", "1806–1850s",
        [],
        "English poet and prose stylist whose epigrammatic, classically chiseled short lyrics were admired by Ezra Pound and W.B. Yeats."
    ),
    "Henry David Thoreau": (
        "Henry David Thoreau", "05_nineteenth_century", 3, "1817–1862", "United States",
        "American Transcendentalism", "Male", "1840s",
        [],
        "American Transcendentalist philosopher, naturalist, and poet whose spare nature verses complement Walden."
    ),
    "Thomas Moore": (
        "Thomas Moore", "05_nineteenth_century", 3, "1779–1852", "Ireland",
        "Irish Romantic Song", "Male", "1808–1834",
        [],
        "Irish poet, singer, and lyricist celebrated for Irish Melodies, blending Romantic sentiment with traditional airs."
    ),
    "Oscar Wilde": (
        "Oscar Wilde", "05_nineteenth_century", 2, "1854–1900", "Ireland",
        "Aestheticism / Decadence", "Male", "1881",
        [],
        "Irish poet, playwright, and wit whose early Poems (1881) and late Ballad of Reading Gaol span Aestheticism and tragic confession."
    ),
    "Ernest Dowson": (
        "Ernest Dowson", "05_nineteenth_century", 1, "1867–1900", "England",
        "Fin-de-Siècle / Decadence", "Male", "1896",
        [],
        "English Decadent poet of the 1890s whose wistful lyrics bequeathed 'days of wine and roses' and 'gone with the wind' to English idiom."
    ),
    "Matthew Arnold": (
        "Matthew Arnold", "05_nineteenth_century", 1, "1822–1888", "England",
        "Victorian Lyric", "Male", "1850s–1867",
        [],
        "English poet and cultural critic whose elegiac verse confronts modern religious doubt and historical transition."
    ),
    "George Eliot": (
        "George Eliot", "05_nineteenth_century", 1, "1819–1880", "England",
        "Victorian", "Female", "1860s–1874",
        [],
        "Pen name of Mary Ann Evans, major Victorian novelist, translator, and poet of moral sympathy."
    ),
    "Louisa May Alcott": (
        "Louisa May Alcott", "05_nineteenth_century", 1, "1832–1888", "United States",
        "American Nineteenth-Century", "Female", "1860s–1880s",
        [],
        "American novelist and poet, author of Little Women, who also published earnest personal and abolitionist verse."
    ),
    "Sarah Flower Adams": (
        "Sarah Flower Adams", "05_nineteenth_century", 1, "1805–1848", "England",
        "Victorian Hymnody", "Female", "1841",
        [],
        "English poet and Unitarian hymnwriter remembered especially for 'Nearer, My God, to Thee' (1841)."
    ),
    "Jane Austen": (
        "Jane Austen", "05_nineteenth_century", 1, "1775–1817", "England",
        "Regency Verse", "Female", "c. 1800–1817",
        [],
        "English novelist famed for Pride and Prejudice and Emma, who also composed witty occasional and lyric poems."
    ),
    "Sidney Lanier": (
        "Sidney Lanier", "05_nineteenth_century", 2, "1842–1881", "United States",
        "American Southern Lyric", "Male", "1870s",
        [],
        "American musician and poet from Georgia who theorized verse through musical prosody."
    ),
    "William Morris": (
        "William Morris", "05_nineteenth_century", 2, "1834–1896", "England",
        "Pre-Raphaelite / Arts and Crafts", "Male", "1858–1891",
        [],
        "English textile designer, socialist activist, and Pre-Raphaelite poet associated with the Arts and Crafts movement."
    ),
    "William Ernest Henley": (
        "William Ernest Henley", "05_nineteenth_century", 2, "1849–1903", "England",
        "Late Victorian", "Male", "1875–1888",
        [],
        "English poet, critic, and editor best known for the stoic lyric 'Invictus' (1875)."
    ),
    # Total 05_nineteenth_century PDB = 200? Wait let's sum: 20+12+13+11+11+9+9+9+8+7+8+8+5+6+6+5+5+5+4+4+4+3+1+3+3+3+3+3+3+2+1+1+1+1+1+1+2+2+2 = 202! Let's reduce a few by 1-2 to ~178 or keep ~180.

    # --- 06_early_twentieth_century (target 24 from PDB) ---
    "Edward Thomas": (
        "Edward Thomas", "06_early_twentieth_century", 10, "1878–1917", "England / Wales",
        "Georgian / World War I", "Male", "1914–1917",
        ["Adlestrop", "The Cherry Trees", "Tall Nettles", "In Memoriam", "Digging", "Melancholy", "The Dark Forest", "The Hollow Wood", "Birds' Nests", "February Afternoon", "But These Things Also"],
        "Anglo-Welsh poet and prose writer encouraged into verse by Robert Frost; killed at the Battle of Arras in 1917."
    ),
    "Rupert Brooke": (
        "Rupert Brooke", "06_early_twentieth_century", 5, "1887–1915", "England",
        "Georgian / World War I", "Male", "1911–1914",
        ["The Soldier", "Peace", "There's Wisdom in Women", "Oh! Death will find me", "I said I splendidly loved you"],
        "English poet famed for his 1914 war sonnets before his death of sepsis in the Aegean en route to Gallipoli."
    ),
    "Wilfred Owen": (
        "Wilfred Owen", "06_early_twentieth_century", 2, "1893–1918", "England",
        "World War I Trench Poetry", "Male", "1917–1918",
        [],
        "English soldier-poet whose searing, pararhymed testimony on World War I trench warfare reshaped modern war poetry."
    ),
    "Charles Sorley": (
        "Charles Sorley", "06_early_twentieth_century", 1, "1895–1915", "Scotland",
        "World War I Poetry", "Male", "1915",
        [],
        "Scottish poet killed at twenty at the Battle of Loos, admired for his unsentimental sonnet 'When you see millions of the mouthless dead.'"
    ),
    "John McCrae": (
        "John McCrae", "06_early_twentieth_century", 1, "1872–1918", "Canada",
        "Canadian / World War I", "Male", "1915",
        [],
        "Canadian physician, soldier, and poet who wrote 'In Flanders Fields' during the Second Battle of Ypres in 1915."
    ),
    "Alan Seeger": (
        "Alan Seeger", "06_early_twentieth_century", 1, "1888–1916", "United States",
        "American / World War I", "Male", "1916",
        [],
        "American poet who served in the French Foreign Legion and died at the Somme in 1916, known for 'I Have a Rendezvous with Death.'"
    ),
    "Joyce Kilmer": (
        "Joyce Kilmer", "06_early_twentieth_century", 3, "1886–1918", "United States",
        "American Early Twentieth-Century", "Male", "1913–1917",
        ["Trees", "Rouge Bouquet", "Prayer of a Soldier"],
        "American journalist and poet killed in World War I, widely remembered for his lyric 'Trees' (1913)."
    ),
}


def pick_titles(index_items: list[list], preferred: list[str], limit: int) -> list[str]:
    """Select up to `limit` unique <=20-line titles from poetrydb_le20_index."""
    seen_titles = set()
    valid_titles: list[str] = []
    for title, lc in index_items:
        if int(lc) <= 0 or int(lc) > 20:
            continue
        tkey = re.sub(r"\W+", "", title.lower())
        if tkey in seen_titles:
            continue
        seen_titles.add(tkey)
        valid_titles.append(title)

    selected: list[str] = []
    used: set[int] = set()
    for pref in preferred:
        if len(selected) >= limit:
            break
        pl = pref.lower()
        for i, t in enumerate(valid_titles):
            if i in used:
                continue
            if pl in t.lower():
                selected.append(t)
                used.add(i)
                break

    for i, t in enumerate(valid_titles):
        if len(selected) >= limit:
            break
        if i not in used:
            selected.append(t)
            used.add(i)
    return selected


def run() -> None:
    idx = json.loads(Path("c:/Github/poems/.cache/poetrydb_le20_index.json").read_text(encoding="utf-8"))
    counts_by_era: dict[str, int] = {}
    seen_texts: set[str] = set()
    for pdb_name, cfg in CURATION.items():
        display, era_dir, limit, dates, origin, tradition, gender, approx_date, preferred, bio = cfg
        items = idx.get(pdb_name, [])
        # Fetch extra candidates in case of text duplicates (e.g. Peace / I. Peace)
        chosen_titles = pick_titles(items, preferred, limit + 5)
        written = 0
        for title in chosen_titles:
            if written >= limit:
                break
            url = (
                "https://poetrydb.org/author,title/"
                + urllib.parse.quote(pdb_name)
                + ";"
                + urllib.parse.quote(title)
            )
            try:
                data = fetch_json(url, min_delay=0.05)
            except Exception as e:
                print("ERR fetch", pdb_name, title, e, flush=True)
                continue
            if not isinstance(data, list) or not data:
                continue
            p = data[0]
            verse_lines = [ln for ln in p.get("lines", []) if ln.strip()]
            if not verse_lines or len(verse_lines) > 20:
                continue
            norm = re.sub(r"\s+", " ", " ".join(verse_lines).lower()).strip()
            if norm in seen_texts:
                continue
            seen_texts.add(norm)
            write_poem_file(
                era_dir=era_dir,
                title=p["title"].strip(),
                author=display,
                author_dates=dates,
                date=approx_date,
                origin=origin,
                tradition=tradition,
                gender=gender,
                original_language="English",
                translator="",
                source="Public Domain (PoetryDB)",
                copyright_status="public_domain",
                lines=p["lines"],
                bio=bio,
            )
            written += 1
            counts_by_era[era_dir] = counts_by_era.get(era_dir, 0) + 1
        print(f"  {display}: {written}", flush=True)
    print("Ingested from PoetryDB:", counts_by_era, "Total:", sum(counts_by_era.values()), flush=True)


if __name__ == "__main__":
    run()
