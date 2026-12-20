"""Download and parse the EU AI Act (Regulation (EU) 2024/1689) from EUR-Lex.

The Official Journal HTML on EUR-Lex marks every provision with a stable id:
``art_5`` (Article 5), ``rct_12`` (Recital 12), ``anx_III`` (Annex III), and
chapters/sections as ``cpt_III`` / ``cpt_III.sct_1``. We use those ids as the
primary keys of the corpus, so every chunk can link straight back to the
authentic text (e.g. https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng#art_5).

Output: one JSON object per provision ("unit") in ``data/processed/units.jsonl``.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

OJ_HTML_URL = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R1689"
ELI_URL = "https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng"
CORPUS_VERSION = "OJ L 2024/1689, 12.7.2024 (original text, before amendments)"

ART_ID = re.compile(r"^art_(\d+[a-z]?)$")
RCT_ID = re.compile(r"^rct_(\d+)$")
ANX_ID = re.compile(r"^anx_([IVXL]+)$")
PARA_ID = re.compile(r"^\d{3}\.\d{3}$")  # e.g. "005.001" = Article 5, paragraph 1
WS = re.compile(r"\s+")


@dataclass
class Part:
    """A paragraph of an article, a numbered point of an annex, or a whole recital."""

    label: str  # "1", "2", "Section A", "" (unlabelled)
    text: str


@dataclass
class Unit:
    id: str  # EUR-Lex anchor id, e.g. "art_5"
    type: str  # "article" | "recital" | "annex"
    number: str  # "5", "12", "III"
    label: str  # "Article 5"
    title: str  # "Prohibited AI practices" ("" for recitals)
    chapter: str = ""
    section: str = ""
    parts: list[Part] = field(default_factory=list)
    url: str = ""

    @property
    def text(self) -> str:
        return "\n".join(p.text for p in self.parts)

    def to_json(self) -> dict:
        d = asdict(self)
        d["text"] = self.text
        return d

    @classmethod
    def from_json(cls, d: dict) -> Unit:
        parts = [Part(**p) for p in d.get("parts", [])]
        keys = {"id", "type", "number", "label", "title", "chapter", "section", "url"}
        return cls(parts=parts, **{k: d[k] for k in keys if k in d})


# --------------------------------------------------------------------------- #
# HTML -> text helpers
# --------------------------------------------------------------------------- #


def clean(text: str) -> str:
    text = WS.sub(" ", text.replace("\xa0", " ")).strip()
    return re.sub(r"\s+\^", "^", text)  # "10 ^25" -> "10^25"


def _strip_noise(root: Tag) -> None:
    """Remove footnotes and footnote markers, which would pollute retrieval."""
    for el in root.select(".oj-note, .oj-note-tag"):
        el.decompose()
    for el in root.select(".oj-super"):  # remaining superscripts are exponents
        el.replace_with("^" + el.get_text())


def render_lines(el: Tag) -> list[str]:
    """Render an element to text lines, keeping "(a) text" points on one line.

    EUR-Lex lays out enumerations as two-column tables: label | content.
    Nested points are indented by two spaces per level, so later steps can tell
    a top-level point "(1)" from a sub-point "(a)" inside it.
    """
    lines: list[str] = []
    for child in el.children:
        if isinstance(child, NavigableString):
            t = clean(str(child))
            if t:
                lines.append(t)
            continue
        if not isinstance(child, Tag):
            continue
        # A <span> holding only inline content (text, links) is one line, like a <p>.
        if child.name == "p" or (child.name == "span" and not child.find(["p", "table", "div"])):
            t = clean(child.get_text(" "))
            if t:
                lines.append(t)
        elif child.name == "table":
            for tr in child.find_all("tr"):
                if tr.find_parent("table") is not child:
                    continue  # nested tables are rendered by the recursive call
                tds = tr.find_all("td", recursive=False)
                # Some annexes use three columns: an empty indent cell, then label | content.
                while len(tds) > 2 and not tds[0].get_text(strip=True):
                    tds = tds[1:]
                if len(tds) >= 2:
                    label = clean(tds[0].get_text(" "))
                    body = render_lines(tds[1])
                    if body:
                        lines.append(f"{label} {body[0].lstrip()}".strip())
                        lines.extend("  " + b for b in body[1:])
                    elif label:
                        lines.append(label)
                else:
                    lines.extend(render_lines(tr))
        elif child.name in {"div", "tbody", "tr", "td", "span", "dl", "dd", "dt"}:
            lines.extend(render_lines(child))
    return lines


ACRONYMS = {"ai": "AI", "eu": "EU", "union": "Union", "smes": "SMEs", "gpai": "GPAI"}


def _sentence_case(text: str) -> str:
    """'PROHIBITED AI PRACTICES' -> 'Prohibited AI practices'."""
    if not text.isupper():
        return text
    words = [w if re.fullmatch(r"[IVXL]+", w) else ACRONYMS.get(w.lower(), w.lower()) for w in text.split()]
    if words:
        words[0] = words[0][:1].upper() + words[0][1:]
    return " ".join(words)


def _heading_text(container: Tag | None, title_id: str) -> str:
    if container is None:
        return ""
    head = container.find("p", recursive=False)
    title = container.find(id=title_id)
    parts = [
        _sentence_case(clean(head.get_text(" "))) if head else "",
        _sentence_case(clean(title.get_text(" "))) if title else "",
    ]
    return " – ".join(p for p in parts if p)


def _enclosing(el: Tag, pattern: str) -> Tag | None:
    rx = re.compile(pattern)
    for parent in el.parents:
        if isinstance(parent, Tag) and parent.get("id") and rx.match(parent["id"]):
            return parent
    return None


# --------------------------------------------------------------------------- #
# Parsers per provision type
# --------------------------------------------------------------------------- #


def parse_article(div: Tag) -> Unit:
    number = ART_ID.match(div["id"]).group(1)
    sti = div.select_one(".oj-sti-art")
    title = clean(sti.get_text(" ")) if sti else ""

    chapter_div = _enclosing(div, r"^cpt_[IVXL]+$")
    section_div = _enclosing(div, r"^cpt_[IVXL]+\.sct_\d+$")
    chapter = _heading_text(chapter_div, f"{chapter_div['id']}.tit_1") if chapter_div else ""
    section = _heading_text(section_div, f"{section_div['id']}.tit_1") if section_div else ""

    parts: list[Part] = []
    para_divs = [c for c in div.find_all("div", recursive=False) if PARA_ID.match(c.get("id", ""))]
    if para_divs:
        for pd in para_divs:
            label = str(int(pd["id"].split(".")[1]))
            text = "\n".join(render_lines(pd))
            parts.append(Part(label=label, text=text))
    else:  # single-paragraph article: content sits directly in the article div
        body = [
            c
            for c in div.children
            if isinstance(c, Tag)
            and "oj-ti-art" not in (c.get("class") or [])
            and "eli-title" not in (c.get("class") or [])
        ]
        lines: list[str] = []
        for c in body:
            wrapper = BeautifulSoup("<div></div>", "lxml").div
            wrapper.append(c.__copy__())
            lines.extend(render_lines(wrapper))
        parts.append(Part(label="", text="\n".join(lines)))

    return Unit(
        id=div["id"],
        type="article",
        number=number,
        label=f"Article {number}",
        title=title,
        chapter=chapter,
        section=section,
        parts=parts,
        url=f"{ELI_URL}#{div['id']}",
    )


def parse_recital(div: Tag) -> Unit:
    number = RCT_ID.match(div["id"]).group(1)
    lines = render_lines(div)
    text = "\n".join(lines)
    text = re.sub(rf"^\({number}\)\s*", "", text)  # drop the leading "(12)"
    return Unit(
        id=div["id"],
        type="recital",
        number=number,
        label=f"Recital {number}",
        title="",
        parts=[Part(label="", text=text)],
        url=f"{ELI_URL}#{div['id']}",
    )


def parse_annex(div: Tag) -> Unit:
    number = ANX_ID.match(div["id"]).group(1)
    titles = [clean(p.get_text(" ")) for p in div.find_all("p", class_="oj-doc-ti", recursive=False)]
    title = titles[1] if len(titles) > 1 else ""

    # Group the annex into parts: every top-level numbered table row becomes one
    # part; free-standing paragraphs (intros, "Section A" headings) are kept with
    # the following point so that headings give context to the content.
    parts: list[Part] = []
    pending: list[str] = []
    section_label = ""
    for child in div.children:
        if not isinstance(child, Tag):
            continue
        classes = child.get("class") or []
        if child.name == "p" and "oj-doc-ti" in classes:
            continue
        if child.name == "p" and "oj-ti-grseq-1" in classes:
            section_label = clean(child.get_text(" "))
            pending.append(section_label)
            continue
        wrapper = BeautifulSoup("<div></div>", "lxml").div
        wrapper.append(child.__copy__())
        lines = render_lines(wrapper)
        if not lines:
            continue
        if child.name == "table":
            first = lines[0]
            m = re.match(r"^(\d+[a-z]?\.|\([a-z]+\)|[A-Z]\.)\s", first)
            label = (section_label + " " if section_label else "") + (m.group(1) if m else "")
            parts.append(Part(label=label.strip(), text="\n".join(pending + lines)))
            pending = []
        else:
            pending.extend(lines)
    if pending:
        parts.append(Part(label=section_label, text="\n".join(pending)))

    return Unit(
        id=div["id"],
        type="annex",
        number=number,
        label=f"Annex {number}",
        title=title,
        parts=parts,
        url=f"{ELI_URL}#{div['id']}",
    )


def parse_html(html: str) -> list[Unit]:
    soup = BeautifulSoup(html, "lxml")
    _strip_noise(soup)
    units: list[Unit] = []
    for div in soup.find_all("div", id=RCT_ID):
        units.append(parse_recital(div))
    for div in soup.find_all("div", id=ART_ID):
        units.append(parse_article(div))
    for div in soup.find_all("div", id=ANX_ID):
        units.append(parse_annex(div))
    return units


# --------------------------------------------------------------------------- #
# I/O
# --------------------------------------------------------------------------- #


def download(url: str = OJ_HTML_URL, dest: Path | None = None) -> str:
    import httpx

    headers = {"User-Agent": "aiact-rag/0.1 (portfolio project; contact via GitHub)"}
    resp = httpx.get(url, headers=headers, timeout=60, follow_redirects=True)
    resp.raise_for_status()
    html = resp.text
    if dest:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html, encoding="utf-8")
    return html


def save_units(units: list[Unit], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for u in units:
            f.write(json.dumps(asdict(u), ensure_ascii=False) + "\n")  # "text" is derived from parts


def load_units(path: Path) -> list[Unit]:
    with path.open(encoding="utf-8") as f:
        return [Unit.from_json(json.loads(line)) for line in f if line.strip()]


def ingest(html_path: Path | None, out_path: Path, raw_dir: Path) -> list[Unit]:
    if html_path is None:
        html_path = raw_dir / "aiact_oj_en.html"
        if not html_path.exists():
            download(dest=html_path)
    units = parse_html(html_path.read_text(encoding="utf-8"))
    save_units(units, out_path)
    return units
