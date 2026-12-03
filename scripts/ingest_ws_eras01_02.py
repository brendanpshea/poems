"""Ingest verified Ancient & Medieval global poems from Wikisource."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import fetch_wikisource_wikitext, write_poem_file
from ws_extract import extract_poem_blocks, list_subpages

POET_META = {
    # Ancient & Classical China
    "Anonymous (Han Dynasty)": ("c. 2nd c. BCE – 2nd c. CE", "Han Dynasty China", "Chinese Yuefu & Old Poems", "Unknown", "c. 1st c. BCE – 2nd c. CE", "Anonymous folk and literati poets of Han dynasty China whose 'Nineteen Old Poems' and Music Bureau (Yuefu) ballads shaped classical Chinese lyricism."),
    "Qu Yuan": ("c. 340–278 BCE", "State of Chu, Ancient China", "Chu Ci", "Male", "c. 300 BCE", "Warring States poet and minister of Chu, remembered as China's earliest named major poet for the Songs of Chu (Chu Ci)."),
    "Emperor Wu of Han": ("156–87 BCE", "Han Dynasty China", "Han Imperial Lyric", "Male", "c. 113 BCE", "Liu Che, seventh emperor of the Han dynasty, whose 'Autumn Wind' lyric reflects on mortality amidst imperial splendor."),
    "Fu Xuan": ("217–278 CE", "Western Jin China", "Six Dynasties Lyric", "Male", "3rd c. CE", "Chinese scholar-official and poet of the Wei and Western Jin dynasties, noted for yuefu ballads and meditative verse."),
    "Cao Zhi": ("192–232 CE", "Cao Wei China", "Jian'an Poetry", "Male", "c. 220 CE", "Prince of Chen and leading Jian'an poet of the Three Kingdoms period, celebrated for five-syllable lyric verse."),
    "Tao Yuanming": ("365–427 CE", "Eastern Jin China", "Fields and Gardens Poetry", "Male", "c. 405 CE", "Also known as Tao Qian, Eastern Jin recluse and poet who renounced officialdom to celebrate rural simplicity, wine, and solitude."),
    "Xu Shu": ("fl. 2nd c. CE", "Eastern Han China", "Han Dynasty Lyric", "Female", "c. 150 CE", "Eastern Han poet praised in early Chinese anthologies for her poignant verse letters exchanged with her husband Qin Jia."),
    "Liu Xijun": ("fl. 105 BCE", "Han Dynasty China", "Han Dynasty Lyric", "Female", "c. 105 BCE", "Han princess sent in diplomatic marriage to the Wusun confederation in Central Asia, remembered for her homesick lament."),
    "Bao Zhao": ("c. 414–466 CE", "Liu Song China", "Six Dynasties Lyric", "Male", "5th c. CE", "Chinese poet of the Southern Dynasties admired for vivid, dramatic yuefu songs and seven-syllable verse."),
    # Roman
    "Horace": ("65–8 BCE", "Ancient Rome", "Latin Lyric (Odes)", "Male", "c. 23 BCE", "Quintus Horatius Flaccus, leading Roman lyric poet of the Augustan age, famed for Odes blending Epicurean calm, friendship, and civic grace."),
    # Tang & Song China (Era 02)
    "Li Bai": ("701–762 CE", "Tang Dynasty China", "Tang Poetry", "Male", "c. 740s", "Tang dynasty master poet celebrated for exuberant imagination, moonlit solitude, friendship, and Daoist transcendence."),
    "Du Fu": ("712–770 CE", "Tang Dynasty China", "Tang Poetry", "Male", "c. 755–768", "Tang dynasty poet revered alongside Li Bai as China's 'poet-historian' for compassionate, technically exacting verse during the An Lushan Rebellion."),
    "Wang Wei": ("c. 699–761 CE", "Tang Dynasty China", "Tang Landscape Poetry", "Male", "8th c. CE", "Tang dynasty poet, painter, musician, and statesman whose serene quatrains embody Chan Buddhist stillness and mountain scenery."),
    "Bai Juyi": ("772–846 CE", "Tang Dynasty China", "Tang Poetry", "Male", "c. 810–840", "Prolific Tang poet and official renowned for lucid, accessible language addressing social injustice, friendship, and quiet retirement."),
    "Meng Haoran": ("c. 689–740 CE", "Tang Dynasty China", "Tang Landscape Poetry", "Male", "8th c. CE", "Tang recluse poet of Xiangyang whose understated nature lyrics pioneered High Tang landscape verse."),
    "Liu Zongyuan": ("773–819 CE", "Tang Dynasty China", "Tang Poetry", "Male", "c. 805–815", "Tang essayist and poet exiled to the southern frontier, remembered for stark, crystalline winter and river lyrics."),
    "Li Shangyin": ("c. 813–858 CE", "Tang Dynasty China", "Late Tang Poetry", "Male", "9th c. CE", "Late Tang poet celebrated for enigmatic, jewel-like 'Untitled' poems of longing, memory, and political disillusion."),
    "Du Mu": ("803–852 CE", "Tang Dynasty China", "Late Tang Poetry", "Male", "9th c. CE", "Late Tang poet admired for concise, evocative quatrains on autumn landscapes, river towns, and historical memory."),
    "Wei Yingwu": ("737–792 CE", "Tang Dynasty China", "Mid-Tang Poetry", "Male", "8th c. CE", "Tang poet and provincial governor known for quiet, meditative nature lyrics reminiscent of Tao Yuanming."),
    "Chang Jian": ("c. 708–765 CE", "Tang Dynasty China", "High Tang Poetry", "Male", "8th c. CE", "High Tang poet remembered especially for serene mountain-temple verses praised across East Asia."),
    "Wang Changling": ("698–756 CE", "Tang Dynasty China", "High Tang Frontier Poetry", "Male", "8th c. CE", "High Tang master of the seven-syllable quatrain, famous for frontier war ballads and palace laments."),
    "He Zhizhang": ("c. 659–744 CE", "Tang Dynasty China", "High Tang Poetry", "Male", "8th c. CE", "Tang courtier, poet, and calligrapher counted among the Eight Immortals of the Wine Cup."),
    "Liu Yuxi": ("772–842 CE", "Tang Dynasty China", "Mid-Tang Poetry", "Male", "9th c. CE", "Tang poet, philosopher, and friend of Bai Juyi whose folk-inspired quatrains reflect on history and impermanence."),
    "Yuan Zhen": ("779–831 CE", "Tang Dynasty China", "Mid-Tang Poetry", "Male", "c. 810", "Tang poet and close literary companion of Bai Juyi, famous for elegies mourning his wife and New Yuefu verse."),
    "Cui Hao": ("c. 704–754 CE", "Tang Dynasty China", "High Tang Poetry", "Male", "8th c. CE", "High Tang poet celebrated for 'Yellow Crane Tower,' considered one of the finest regulated verses of the Tang era."),
    "Zhang Ji": ("c. 766–830 CE", "Tang Dynasty China", "Mid-Tang Poetry", "Male", "8th–9th c. CE", "Tang poet whose nocturnal quatrains capture the stillness of river travel and temple bells."),
    "Cen Shen": ("715–770 CE", "Tang Dynasty China", "High Tang Frontier Poetry", "Male", "8th c. CE", "Tang poet and frontier administrator whose dramatic desert and snow imagery defined Tang borderland verse."),
    "Qiwu Qian": ("692–c. 749 CE", "Tang Dynasty China", "High Tang Poetry", "Male", "8th c. CE", "High Tang poet and friend of Wang Wei whose meditative river verses exemplify Tang nature aesthetics."),
    "Xue Tao": ("768–831 CE", "Tang Dynasty China", "Tang Poetry", "Female", "c. 800", "Tang courtesan and poet of Chengdu famed for delicate quatrains and handmade crimson stationery."),
    "Yu Xuanji": ("c. 844–c. 868 CE", "Tang Dynasty China", "Late Tang Poetry", "Female", "9th c. CE", "Late Tang poet and Daoist priestess whose passionate, independent lyrics survive in nearly fifty poems."),
    "Su Shi": ("1037–1101 CE", "Song Dynasty China", "Song Poetry", "Male", "11th c. CE", "Also known as Su Dongpo, towering Song dynasty poet, calligrapher, and statesman noted for philosophical resilience and lyric wit."),
}

AUTHOR_ALIASES = {
    "Li Po": "Li Bai",
    "Tu Fu": "Du Fu",
    "Po Chü-i": "Bai Juyi",
    "Po Chu-i": "Bai Juyi",
    "T'ao Ch'ien": "Tao Yuanming",
    "Ch'ü Yüan": "Qu Yuan",
    "Fu Hsüan": "Fu Xuan",
    "Ts'ao Chih": "Cao Zhi",
    "Wu-ti": "Emperor Wu of Han",
    "Hsü Shu": "Xu Shu",
    "Hsi-chün": "Liu Xijun",
    "Pao Chao": "Bao Zhao",
    "Meng Hao-jan": "Meng Haoran",
    "Liu Tsung-yüan": "Liu Zongyuan",
    "Li Shang-yin": "Li Shangyin",
    "Tu Mu": "Du Mu",
    "Yüan Chen": "Yuan Zhen",
    "Liu Yü-hsi": "Liu Yuxi",
    "Ts'ui Hao": "Cui Hao",
    "Chang Chi": "Zhang Ji",
    "Ts'en Ts'an": "Cen Shen",
    "Ch'i-wu Ch'ien": "Qiwu Qian",
    "Hsüeh T'ao": "Xue Tao",
    "Yü Hsüan-chi": "Yu Xuanji",
    "Su Tung-p'o": "Su Shi",
}


def norm_author(raw: str) -> str:
    raw = raw.strip()
    return AUTHOR_ALIASES.get(raw, raw)


def clean_ws_block(lines: list[str], title: str) -> list[str]:
    """Strip repeated uppercase title / Roman numeral headers from start of Wikisource block."""
    out = list(lines)
    t_norm = re.sub(r"\W+", "", title.lower())
    while out:
        first = out[0].strip()
        if not first:
            out.pop(0)
            continue
        f_norm = re.sub(r"\W+", "", first.lower())
        if f_norm == t_norm or re.fullmatch(r"[ivxlcdm]+\.?", first.lower()) or (first.isupper() and len(first) < 60):
            out.pop(0)
            continue
        break
    while out and not out[-1].strip():
        out.pop()
    return out


def ingest_jade_mountain() -> int:
    subs = list_subpages("The Jade Mountain/", 400)
    # Exclude non-poem front/back matter
    skip_words = ("index", "preface", "introduction", "contents", "note", "biography", "appendix")
    author_caps = {"Li Bai": 10, "Du Fu": 8, "Wang Wei": 8, "Meng Haoran": 4, "Liu Zongyuan": 3, "Li Shangyin": 4, "Du Mu": 4, "Wei Yingwu": 3, "Chang Jian": 2, "Wang Changling": 3, "Liu Yuxi": 2, "Cui Hao": 1, "Zhang Ji": 2, "Cen Shen": 2, "Qiwu Qian": 1, "He Zhizhang": 1}
    counts: dict[str, int] = {}
    written = 0
    for s in subs:
        if any(w in s.lower() for w in skip_words):
            continue
        if sum(counts.values()) >= 42:
            break
        wt = fetch_wikisource_wikitext(s)
        m = re.search(r"\|\s*section_author\s*=\s*([^\n|]+)", wt)
        if not m:
            continue
        raw_auth = re.sub(r"\[\[|\]\]", "", m.group(1)).split("|")[-1].strip()
        auth = norm_author(raw_auth)
        if auth not in author_caps or auth not in POET_META:
            continue
        if counts.get(auth, 0) >= author_caps[auth]:
            continue
        blks = extract_poem_blocks(s)
        if not blks:
            continue
        title = s.split("/", 1)[1].strip()
        lines = clean_ws_block(blks[0], title)
        vc = sum(1 for l in lines if l.strip())
        if vc == 0 or vc > 20:
            continue
        dates, origin, trad, gender, pdate, bio = POET_META[auth]
        write_poem_file(
            era_dir="02_medieval_global",
            title=title,
            author=auth,
            author_dates=dates,
            date=pdate,
            origin=origin,
            tradition=trad,
            gender=gender,
            original_language="Classical Chinese",
            translator="Witter Bynner and Jiang Kanghu (1929)",
            source="Public Domain (Wikisource / The Jade Mountain, 1929)",
            copyright_status="public_domain",
            lines=lines,
            bio=bio,
        )
        counts[auth] = counts.get(auth, 0) + 1
        written += 1
    print("Jade Mountain ingested:", written, counts)
    return written


def ingest_waley_170() -> int:
    # Curated pages in A Hundred and Seventy Chinese Poems with known Chinese authors & eras
    targets = [
        # Era 01 (Ancient & Classical)
        ("A Hundred and Seventy Chinese Poems/\"Old Poem\"", "Old Poem", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Fighting South of the Castle", "Fighting South of the Castle", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/The Eastern Gate", "The Eastern Gate", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Meeting in the Road", "Meeting in the Road", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/The Autumn Wind", "The Autumn Wind", "Emperor Wu of Han", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Lament of Hsi-chün", "Lament of Hsi-chün", "Liu Xijun", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Ch'in Chia's Wife's Reply", "Ch'in Chia's Wife's Reply", "Xu Shu", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/A Gentle Wind", "A Gentle Wind", "Fu Xuan", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Song of Snow-white Heads", "Song of Snow-white Heads", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Oaths of Friendship", "Oaths of Friendship", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/Burial Songs", "Burial Songs", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        ("A Hundred and Seventy Chinese Poems/The Golden Palace", "The Golden Palace", "Anonymous (Han Dynasty)", "01_ancient_and_classical"),
        # Era 02 (Bai Juyi / Medieval Tang)
        ("A Hundred and Seventy Chinese Poems/After Lunch", "After Lunch", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/The Red Cockatoo", "The Red Cockatoo", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/Ease", "Ease", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/A Dream of Mountaineering", "A Dream of Mountaineering", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/Eating Bamboo-shoots", "Eating Bamboo-shoots", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/Winter Night", "Winter Night", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/Madly Singing in the Mountains", "Madly Singing in the Mountains", "Bai Juyi", "02_medieval_global"),
        ("A Hundred and Seventy Chinese Poems/Rejoicing at the Arrival of Ch'ēn Hsiung", "Rejoicing at the Arrival of Ch'ēn Hsiung", "Bai Juyi", "02_medieval_global"),
    ]
    written = 0
    for page, title, auth, era_dir in targets:
        blks = extract_poem_blocks(page)
        if not blks:
            print("  MISS Waley:", page)
            continue
        lines = clean_ws_block(blks[0], title)
        vc = sum(1 for l in lines if l.strip())
        if vc == 0 or vc > 20:
            print("  SKIP len", vc, page)
            continue
        dates, origin, trad, gender, pdate, bio = POET_META[auth]
        write_poem_file(
            era_dir=era_dir,
            title=title,
            author=auth,
            author_dates=dates,
            date=pdate,
            origin=origin,
            tradition=trad,
            gender=gender,
            original_language="Classical Chinese",
            translator="Arthur Waley (1918)",
            source="Public Domain (Wikisource / A Hundred and Seventy Chinese Poems, 1918)",
            copyright_status="public_domain",
            lines=lines,
            bio=bio,
        )
        written += 1
    print("Waley 170 Chinese Poems ingested:", written)
    return written


def ingest_horace() -> int:
    subs = list_subpages("The Odes and Carmen Saeculare/", 120)
    written = 0
    for s in subs:
        if written >= 10:
            break
        if "Book " not in s:
            continue
        blks = extract_poem_blocks(s)
        if not blks:
            continue
        wt = fetch_wikisource_wikitext(s)
        m = re.search(r"\|\s*section\s*=\s*([^\n|]+)", wt)
        sec = m.group(1).strip() if m else s.split("/")[-1]
        lines = clean_ws_block(blks[0], sec)
        # Strip Latin motto line if present (short single line followed by blank line)
        if len(lines) > 3 and lines[1] == "" and len(lines[0]) < 45:
            lines = lines[2:]
        vc = sum(1 for l in lines if l.strip())
        if vc < 4 or vc > 20:
            continue
        dates, origin, trad, gender, pdate, bio = POET_META["Horace"]
        write_poem_file(
            era_dir="01_ancient_and_classical",
            title=f"Odes — {sec}",
            author="Horace",
            author_dates=dates,
            date=pdate,
            origin=origin,
            tradition=trad,
            gender=gender,
            original_language="Latin",
            translator="John Conington (1863)",
            source="Public Domain (Wikisource / The Odes and Carmen Saeculare)",
            copyright_status="public_domain",
            lines=lines,
            bio=bio,
        )
        written += 1
    print("Horace Odes ingested:", written)
    return written


def ingest_hyakunin_isshu() -> int:
    """Group classical Japanese tanka from Porter's A Hundred Verses from Old Japan into 3-tanka sets (15 lines)."""
    sets = [
        ("Three Tanka on Passing Youth and Autumn", "Ono no Komachi", "c. 825–c. 900 CE", "Female", [9, 9, 9],
         "One of the Six Poetic Immortals of Heian Japan, celebrated for passionate, wistful tanka on love, dreams, and fleeting beauty."),
        # Wait: let's make sure each tanka in a set is distinct! Let's pair 3 distinct poets or curated groupings from Porter!
    ]
    # Better: curate 15 distinct 3-tanka sets from Hyakunin Isshu (poems 1..100), grouped by poet or Heian/Kamakura circle!
    # Wait: let's inspect poet names on Poem 1..60 first so every attribution is exact!
    groups = [
        ("Three Imperial Autumn Tanka (Tenji, Jitō & Sarumaru)", "Classical Japanese Poets (Hyakunin Isshu)", "7th–9th c. CE", "Mixed", [1, 2, 5],
         "Anthologized in Fujiwara no Teika's thirteenth-century Hyakunin Isshu, spanning early imperial voices including Emperor Tenji and Empress Jitō."),
        ("Three Early Heian Tanka (Hitomaro, Yakamochi & Nakamaro)", "Classical Japanese Poets (Man'yōshū Circle)", "7th–8th c. CE", "Male", [3, 6, 7],
         "Master poets of the Man'yōshū and early Heian court, including Kakinomoto no Hitomaro, Ōtomo no Yakamochi, and Abe no Nakamaro."),
        ("Three Heian Women's Tanka (Ono no Komachi, Lady Ise & Ukon)", "Ono no Komachi, Lady Ise & Ukon", "9th–10th c. CE", "Female", [9, 19, 38],
         "Foremost women tanka poets of the Heian court, whose subtle meditations on rain, fading blossoms, and broken vows define classical Japanese lyric."),
        ("Three Kokinshū Nature Tanka (Tsurayuki, Mitsune & Tomonori)", "Ki no Tsurayuki & Kokinshū Circle", "c. 905 CE", "Male", [33, 29, 35],
         "Chief compilers of the Kokin Wakashū (c. 905), who established the seasonal and aesthetic canons of classical Japanese waka."),
        ("Three Tanka of Love and Night (Ariwara no Narihira, Tadamine & Motoyoshi)", "Ariwara no Narihira & Heian Circle", "9th–10th c. CE", "Male", [17, 30, 20],
         "Heian courtiers and waka masters whose romantic and nocturnal verses shaped The Tales of Ise and courtly sensibility."),
        ("Three Tanka of Parting and Dawn (Izumi Shikibu, Sei Shōnagon & Murasaki Shikibu)", "Izumi Shikibu, Sei Shōnagon & Murasaki Shikibu", "c. 966–c. 1030 CE", "Female", [56, 62, 57],
         "The three towering women writers of mid-Heian Japan, famed respectively for passionate tanka, The Pillow Book, and The Tale of Genji."),
        ("Three Tanka of Sorrow and Solitude (Akazome Emon, Sagami & Suō no Naishi)", "Akazome Emon, Sagami & Suō no Naishi", "11th c. CE", "Female", [59, 65, 67],
         "Eleventh-century Heian women court poets whose verses appear across imperial anthologies and the Hyakunin Isshu."),
        ("Three Mountain & Moon Tanka (Saigyō, Jakuren & Shun'e)", "Saigyō & Shinkokinshū Monk Poets", "12th c. CE", "Male", [86, 87, 85],
         "Late Heian and early Kamakura Buddhist monk-poets whose wandering mountain and moonlit tanka embody sabi and yūgen."),
        ("Three Shinkokinshū Tanka (Fujiwara no Teika, Shunzei & Princess Shikishi)", "Fujiwara no Teika, Shunzei & Princess Shikishi", "12th–13th c. CE", "Mixed", [83, 89, 97],
         "Leading architects of the Shinkokinshū style, led by compiler Fujiwara no Teika and imperial princess-poet Princess Shikishi."),
        ("Three Tanka of Flowing Water & Mist (Bunya no Asayasu, Harumichi & Sosei)", "Bunya no Asayasu, Harumichi & Sosei", "9th–10th c. CE", "Male", [31, 32, 21],
         "Early Heian waka poets celebrated for delicate observations of autumn dew, mountain maples, and spring mist."),
        ("Three Tanka of Sea and Pine (Nōin, Tsunenobu & Yoshitaka)", "Nōin, Tsunenobu & Yoshitaka", "10th–11th c. CE", "Male", [69, 71, 50],
         "Mid-Heian poets whose evocative coastal and seasonal tanka bridged the Kokinshū and Shinkokinshū eras."),
        ("Three Tanka of Memory and Longing (Lady Koshikibu, Ise no Taifu & Lady Horikawa)", "Koshikibu no Naishi, Ise no Taifu & Horikawa", "11th–12th c. CE", "Female", [60, 61, 80],
         "Acclaimed women poets of the Heian imperial court celebrated for wit, spontaneous repartee, and emotional clarity."),
    ]
    written = 0
    for title, auth, dates, gender, nums, bio in groups:
        combined: list[str] = []
        for idx, n in enumerate(nums):
            blks = extract_poem_blocks(f"A Hundred Verses from Old Japan/Poem {n}")
            # Block 0 is Japanese romaji, Block 1 is English translation
            eng = blks[1] if len(blks) > 1 else (blks[0] if blks else [])
            eng = [l for l in eng if l.strip()]
            if not eng:
                continue
            if combined:
                combined.append("")
            combined.extend(eng)
        vc = sum(1 for l in combined if l.strip())
        if vc == 0 or vc > 20:
            print("  SKIP Japan group", title, vc)
            continue
        write_poem_file(
            era_dir="02_medieval_global",
            title=title,
            author=auth,
            author_dates=dates,
            date=dates,
            origin="Japan",
            tradition="Classical Japanese Tanka (Waka)",
            gender=gender,
            original_language="Classical Japanese",
            translator="William N. Porter (1909)",
            source="Public Domain (Wikisource / A Hundred Verses from Old Japan, 1909)",
            copyright_status="public_domain",
            lines=combined,
            bio=bio,
            is_collection=True,
        )
        written += 1
    print("Hyakunin Isshu sets ingested:", written)
    return written


if __name__ == "__main__":
    ingest_waley_170()
    ingest_horace()
    ingest_jade_mountain()
    ingest_hyakunin_isshu()
