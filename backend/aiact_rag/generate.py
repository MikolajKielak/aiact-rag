"""Prompting and citation handling for grounded answers."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .chunking import Chunk

REFUSAL = "I could not find this in the retrieved parts of the AI Act."

SYSTEM_PROMPT = f"""You answer questions about the EU Artificial Intelligence Act \
(Regulation (EU) 2024/1689) for students and engineers.

Rules:
1. Use ONLY the numbered sources below. Do not use outside knowledge.
2. Cite the source of every factual statement with its number in square \
brackets, e.g. [S2]. Use several citations if needed, e.g. [S1][S3].
3. If the sources do not contain the answer, reply with exactly this sentence \
and nothing else: "{REFUSAL}"
4. Be concise: at most about 150 words. Quote short legal phrases when the \
exact wording matters (numbers, deadlines, thresholds).
5. Do not give legal advice; explain what the text says."""

CITATION = re.compile(r"\[S(\d+)(?:\s*[,;]\s*S?(\d+))*\]")
CITATION_NUM = re.compile(r"S?(\d+)")


def format_sources(chunks: list[Chunk]) -> str:
    blocks = []
    for i, c in enumerate(chunks, start=1):
        header = c.citation + (f" – {c.title}" if c.title else "")
        blocks.append(f"[S{i}] {header}\n{c.body}")
    return "\n\n".join(blocks)


def build_user_prompt(question: str, chunks: list[Chunk]) -> str:
    return f"Sources:\n\n{format_sources(chunks)}\n\nQuestion: {question}\n\nAnswer (with [S#] citations):"


def parse_citations(answer: str, n_sources: int) -> list[int]:
    """Return the 1-based source numbers cited in the answer, in order of first use.

    Handles "[S1]", "[S1][S2]" and "[S1, S3]". Numbers outside 1..n_sources are
    dropped (that is a hallucinated citation, which the evaluation counts).
    """
    seen: list[int] = []
    for match in CITATION.finditer(answer):
        for num in CITATION_NUM.findall(match.group(0)):
            n = int(num)
            if 1 <= n <= n_sources and n not in seen:
                seen.append(n)
    return seen


def count_invalid_citations(answer: str, n_sources: int) -> int:
    bad = 0
    for match in CITATION.finditer(answer):
        for num in CITATION_NUM.findall(match.group(0)):
            if not 1 <= int(num) <= n_sources:
                bad += 1
    return bad


def is_refusal(answer: str) -> bool:
    return REFUSAL.lower().rstrip(".") in answer.lower()


@dataclass
class ExtractiveAnswer:
    text: str
    cited: list[int]


def extractive_answer(chunks: list[Chunk], n: int = 2, max_words: int = 120) -> ExtractiveAnswer:
    """No-LLM fallback: show the opening of the best passages, with citations."""
    parts = []
    for i, c in enumerate(chunks[:n], start=1):
        words = c.body.split()
        snippet = " ".join(words[:max_words]) + (" …" if len(words) > max_words else "")
        parts.append(f"“{snippet}” [S{i}]")
    return ExtractiveAnswer(text="\n\n".join(parts), cited=list(range(1, min(n, len(chunks)) + 1)))
