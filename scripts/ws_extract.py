"""Utilities for listing and extracting poems cleanly from Wikisource pages."""

from __future__ import annotations

import html
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anthology_lib import fetch_json, fetch_wikisource_html


def list_subpages(prefix: str, limit: int = 500) -> list[str]:
    """List Wikisource subpages matching prefix (e.g. 'Gitanjali/')."""
    qs = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "allpages",
            "apprefix": prefix,
            "aplimit": min(limit, 500),
            "format": "json",
        }
    )
    data = fetch_json("https://en.wikisource.org/w/api.php?" + qs, min_delay=0.35)
    return [p["title"] for p in data.get("query", {}).get("allpages", [])]


class _PoemHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.poem_blocks: list[list[str]] = []
        self._in_poem = False
        self._poem_depth = 0
        self._skip_depth = 0
        self._current_block: list[str] = []
        self._current_line: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_dict = dict(attrs)
        cls = (attr_dict.get("class") or "").split()
        if self._skip_depth > 0:
            self._skip_depth += 1
            return
        if (
            "pagenum" in cls
            or "ws-pagenum" in cls
            or "pagenum-inner" in cls
            or "ws-noexport" in cls
            or "reference" in cls
            or tag in ("sup", "style", "script")
        ):
            if self._in_poem:
                self._skip_depth = 1
            return

        if tag == "div" and (
            "poem" in cls or "ws-poem" in cls or "wst-block-center" in cls
        ):
            if not self._in_poem:
                self._in_poem = True
                self._poem_depth = 1
                self._current_block = []
                self._current_line = []
            else:
                self._poem_depth += 1
            return

        if self._in_poem:
            if tag == "div":
                self._poem_depth += 1
                if "ws-poem-stanza" in cls and self._current_block and self._current_block[-1] != "":
                    self._current_block.append("")
            elif tag == "br":
                line = "".join(self._current_line).strip()
                if line or (self._current_block and self._current_block[-1] != ""):
                    self._current_block.append(line)
                self._current_line = []
            elif tag == "p":
                if self._current_line:
                    self._current_block.append("".join(self._current_line).strip())
                    self._current_line = []
                if self._current_block and self._current_block[-1] != "":
                    self._current_block.append("")

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if not self._in_poem:
            return
        if tag == "p":
            if self._current_line:
                self._current_block.append("".join(self._current_line).strip())
                self._current_line = []
            if self._current_block and self._current_block[-1] != "":
                self._current_block.append("")
        elif tag == "div":
            self._poem_depth -= 1
            if self._poem_depth == 0:
                if self._current_line:
                    self._current_block.append("".join(self._current_line).strip())
                    self._current_line = []
                self.poem_blocks.append(self._current_block)
                self._in_poem = False

    def handle_data(self, data: str) -> None:
        if self._in_poem and self._skip_depth == 0:
            self._current_line.append(data)


def extract_poem_blocks(title: str) -> list[list[str]]:
    """Return extracted poem line lists from a Wikisource page."""
    raw_html = fetch_wikisource_html(title)
    parser = _PoemHTMLParser()
    parser.feed(raw_html)
    cleaned_blocks: list[list[str]] = []
    for blk in parser.poem_blocks:
        lines: list[str] = []
        prev_blank = True
        for ln in blk:
            s = html.unescape(ln).replace("\xa0", " ").replace("\u200b", "").strip()
            s = re.sub(r"\s+", " ", s)
            if not s:
                if not prev_blank:
                    lines.append("")
                prev_blank = True
            else:
                lines.append(s)
                prev_blank = False
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        if lines:
            cleaned_blocks.append(lines)
    return cleaned_blocks


def extract_prose_poem_paragraphs(title: str) -> list[str]:
    """Extract paragraph lines from prose-poem pages (e.g. Tagore's Gitanjali)."""
    raw_html = fetch_wikisource_html(title)
    idx = raw_html.find("prp-pages-output")
    if idx == -1:
        idx = raw_html.find("mw-parser-output")
    chunk = raw_html[idx:] if idx != -1 else raw_html
    chunk = re.sub(r"<style.*?</style>", "", chunk, flags=re.DOTALL)
    chunk = re.sub(r'<div class="wst-center.*?</div>', "", chunk, flags=re.DOTALL)
    chunk = re.sub(r'<span class="pagenum.*?</span>\s*</span>', "", chunk, flags=re.DOTALL)
    ps = re.findall(r"<p\b[^>]*>(.*?)</p>", chunk, flags=re.DOTALL)
    out: list[str] = []
    for p in ps:
        txt = re.sub(r"<sup.*?</sup>", "", p, flags=re.DOTALL)
        txt = re.sub(r"<br\s*/?>", "\n", txt)
        txt = re.sub(r"<[^>]+>", "", txt)
        txt = html.unescape(txt).replace("\xa0", " ").replace("\u200b", "").strip()
        for ln in txt.splitlines():
            s = re.sub(r"\s+", " ", ln).strip()
            if s and not re.fullmatch(r"\d+|[IVXLCDM]+", s):
                out.append(s)
    return out


if __name__ == "__main__":
    for test_title in [
        "Harmonium (Stevens)/Anecdote of the Jar",
        "The Jade Mountain/A Bitter Love",
        "The Golden Threshold/Folk Songs/Coromandel Fishers",
    ]:
        blks = extract_poem_blocks(test_title)
        print("===", test_title, "blocks:", len(blks))
        for b in blks:
            print("  lines:", len([x for x in b if x]), b)
