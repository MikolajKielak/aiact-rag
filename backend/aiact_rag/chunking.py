"""Three chunking strategies, so their effect on retrieval can be measured.

* ``structural`` – follows the legal structure: one chunk per article paragraph,
  annex point or recital. Long paragraphs are split on enumerated points, never
  mid-sentence, and each of the 68 definitions in Article 3 is its own chunk.
  Citations are precise: "Article 5(1)", "Article 3, point (4)", "Annex III, point 4.".
* ``fixed`` – the common baseline: sliding windows of N words with overlap,
  ignoring structure (but never crossing provision boundaries).
* ``unit`` – one chunk per whole article / annex / recital, split only if huge.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .ingest import Unit

POINT = re.compile(r"^\((\d+[a-z]?|[a-z]{1,4})\)\s")  # top-level points only (no indent)
SENTENCE_END = re.compile(r"(?<=[.;])\s+(?=[A-Z(‘])")


@dataclass
class Chunk:
    id: str  # "structural:art_5:1"
    unit_id: str  # "art_5"
    unit_type: str  # "article" | "recital" | "annex"
    citation: str  # "Article 5(1)"
    title: str  # "Prohibited AI practices"
    body: str  # text shown to users and sent to the LLM
    url: str

    @property
    def text(self) -> str:
        """Text that gets indexed: a short header gives each chunk its context."""
        header = self.citation + (f" – {self.title}" if self.title else "")
        return f"{header}\n{self.body}"

    def to_json(self) -> dict:
        return {
            "id": self.id,
            "unit_id": self.unit_id,
            "unit_type": self.unit_type,
            "citation": self.citation,
            "title": self.title,
            "body": self.body,
            "url": self.url,
        }


def _words(text: str) -> int:
    return len(text.split())


def _part_citation(unit: Unit, part_label: str) -> str:
    if not part_label:
        return unit.label
    if unit.type == "article":
        return f"{unit.label}({part_label})"
    if unit.type == "annex":
        return f"{unit.label}, {'point ' if part_label[0].isdigit() else ''}{part_label}"
    return unit.label


def _group_lines(lines: list[str], target_words: int) -> list[list[str]]:
    """Greedily pack whole lines into groups of about ``target_words``.

    A lead-in line ending with ':' (e.g. "the following definitions apply:") is
    repeated at the start of every group so each chunk stays self-explanatory.
    """
    lead: list[str] = []
    if len(lines) > 1 and lines[0].rstrip().endswith(":"):
        lead, lines = [lines[0]], lines[1:]
    # Very long single lines (typical of recitals) are cut at sentence ends.
    split_lines: list[str] = []
    for line in lines:
        if _words(line) > target_words * 1.5:
            split_lines.extend(s for s in SENTENCE_END.split(line) if s.strip())
        else:
            split_lines.append(line)
    lines = split_lines
    groups: list[list[str]] = []
    current: list[str] = []
    count = 0
    for line in lines:
        n = _words(line)
        starts_point = bool(POINT.match(line))
        if current and count + n > target_words and (starts_point or count > target_words * 1.5):
            groups.append(lead + current)
            current, count = [], 0
        current.append(line)
        count += n
    if current:
        groups.append(lead + current)
    return groups


def _definition_groups(lines: list[str]) -> list[list[str]]:
    """One group per definition, keeping indented sub-points with their definition.

    The lead-in ("the following definitions apply:") is dropped: each definition
    reads on its own, and repeating the line would dilute 68 very short chunks.
    """
    groups: list[list[str]] = []
    for line in lines:
        if POINT.match(line):
            groups.append([line])
        elif groups:
            groups[-1].append(line)
    return groups


def _points_range(lines: list[str]) -> str:
    labels = [m.group(1) for line in lines if (m := POINT.match(line))]
    if not labels:
        return ""
    return f"point ({labels[0]})" if len(labels) == 1 else f"points ({labels[0]})–({labels[-1]})"


def structural_chunks(units: list[Unit], max_words: int = 350, target_words: int = 220) -> list[Chunk]:
    chunks: list[Chunk] = []
    for unit in units:
        for p_idx, part in enumerate(unit.parts):
            base_citation = _part_citation(unit, part.label)
            lines = part.text.split("\n")
            # Definitions are unrelated to each other, so packing them together hides each term.
            definitions = _definition_groups(lines) if unit.title == "Definitions" else []
            if not definitions and _words(part.text) <= max_words:
                chunks.append(
                    Chunk(
                        id=f"structural:{unit.id}:{p_idx}",
                        unit_id=unit.id,
                        unit_type=unit.type,
                        citation=base_citation,
                        title=unit.title,
                        body=part.text,
                        url=unit.url,
                    )
                )
                continue
            for g_idx, group in enumerate(definitions or _group_lines(lines, target_words)):
                rng = _points_range(group)
                citation = f"{base_citation}, {rng}" if rng else base_citation
                chunks.append(
                    Chunk(
                        id=f"structural:{unit.id}:{p_idx}.{g_idx}",
                        unit_id=unit.id,
                        unit_type=unit.type,
                        citation=citation,
                        title=unit.title,
                        body="\n".join(group),
                        url=unit.url,
                    )
                )
    return chunks


def fixed_chunks(units: list[Unit], size: int = 200, overlap: int = 40) -> list[Chunk]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    chunks: list[Chunk] = []
    step = size - overlap
    for unit in units:
        words = unit.text.split()
        for i, start in enumerate(range(0, max(len(words) - overlap, 1), step)):
            body = " ".join(words[start : start + size])
            chunks.append(
                Chunk(
                    id=f"fixed:{unit.id}:{i}",
                    unit_id=unit.id,
                    unit_type=unit.type,
                    citation=unit.label,
                    title=unit.title,
                    body=body,
                    url=unit.url,
                )
            )
    return chunks


def unit_chunks(units: list[Unit], max_words: int = 900) -> list[Chunk]:
    chunks: list[Chunk] = []
    for unit in units:
        lines = unit.text.split("\n")
        groups = [lines] if _words(unit.text) <= max_words else _group_lines(lines, max_words)
        for i, group in enumerate(groups):
            chunks.append(
                Chunk(
                    id=f"unit:{unit.id}:{i}",
                    unit_id=unit.id,
                    unit_type=unit.type,
                    citation=unit.label,
                    title=unit.title,
                    body="\n".join(group),
                    url=unit.url,
                )
            )
    return chunks


CHUNKERS = {
    "structural": structural_chunks,
    "fixed": fixed_chunks,
    "unit": unit_chunks,
}


def make_chunks(units: list[Unit], strategy: str, **params) -> list[Chunk]:
    try:
        fn = CHUNKERS[strategy]
    except KeyError as e:
        raise ValueError(f"Unknown chunker '{strategy}'. Options: {sorted(CHUNKERS)}") from e
    return fn(units, **params)
