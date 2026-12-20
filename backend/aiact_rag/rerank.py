"""Optional second stage: re-score the top candidates with a cross-encoder.

A bi-encoder (or BM25) embeds query and passage separately; a cross-encoder
reads them together, which is slower but usually more accurate. We therefore
retrieve ~20-50 candidates cheaply and rerank only those.
"""

from __future__ import annotations

from .chunking import Chunk
from .retrieval import Hit

DEFAULT_RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class CrossEncoderReranker:
    def __init__(self, model_name: str = DEFAULT_RERANKER):
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as e:  # pragma: no cover - depends on optional extra
            raise RuntimeError("Reranking needs the optional 'dense' extra: pip install -e '.[dense]'") from e
        self.model_name = model_name
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, hits: list[Hit], chunks: list[Chunk], k: int) -> list[Hit]:
        if not hits:
            return []
        pairs = [(query, chunks[h.index].text) for h in hits]
        scores = self.model.predict(pairs)
        order = sorted(zip(hits, scores, strict=True), key=lambda x: -float(x[1]))
        return [Hit(h.index, float(s)) for h, s in order[:k]]
