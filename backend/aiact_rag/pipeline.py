"""The RAG pipeline: chunk -> retrieve -> (rerank) -> generate with citations."""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass, field
from functools import cached_property
from pathlib import Path

from .chunking import Chunk, make_chunks
from .generate import (
    REFUSAL,
    SYSTEM_PROMPT,
    build_user_prompt,
    count_invalid_citations,
    extractive_answer,
    is_refusal,
    parse_citations,
)
from .ingest import CORPUS_VERSION, Unit, load_units
from .llm import BaseLLM, NoLLM, make_llm
from .retrieval import BM25Retriever, EmbeddingRetriever, Hit, HybridRetriever, LSARetriever, Retriever

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("AIACT_DATA_DIR", ROOT / "data"))
UNITS_PATH = DATA_DIR / "processed" / "units.jsonl"
CACHE_DIR = DATA_DIR / "cache"

MODELS_DIR = DATA_DIR / "models"  # fine-tuned models, not in git
DEFAULT_EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
RETRIEVERS = ("bm25", "lsa", "dense", "hybrid", "hybrid-lsa")


@dataclass(frozen=True)
class RAGConfig:
    chunker: str = "structural"
    retriever: str = "hybrid"  # bm25 | lsa | dense | hybrid (bm25+dense) | hybrid-lsa (bm25+lsa)
    rerank: bool = False
    k_candidates: int = 30  # retrieved before reranking
    k_context: int = 5  # chunks passed to the LLM
    embedding_model: str = DEFAULT_EMBEDDING_MODEL

    @property
    def name(self) -> str:
        name = f"{self.chunker}/{self.retriever}"
        if self.retriever in {"dense", "hybrid"} and self.embedding_model != DEFAULT_EMBEDDING_MODEL:
            name += f"[{Path(self.embedding_model).name}]"
        return name + ("+rerank" if self.rerank else "")


@dataclass
class Answer:
    question: str
    answer: str
    refused: bool
    citations: list[dict]  # sources the answer actually cites
    sources: list[dict]  # all sources given to the LLM, in rank order
    config: dict
    llm: dict
    timings_ms: dict = field(default_factory=dict)
    usage: dict = field(default_factory=dict)
    invalid_citations: int = 0

    def to_json(self) -> dict:
        return asdict(self)


class RAGSystem:
    """Holds the corpus and caches chunkings, indexes and models across configs."""

    def __init__(self, units: list[Unit] | None = None, llm: BaseLLM | None = None, cache_dir: Path = CACHE_DIR):
        self.units = units if units is not None else load_units(UNITS_PATH)
        self.unit_by_id = {u.id: u for u in self.units}
        self.llm = llm if llm is not None else make_llm()
        self.cache_dir = cache_dir
        self._chunks: dict[str, list[Chunk]] = {}
        self._retrievers: dict[tuple, Retriever] = {}
        self._reranker = None

    corpus_version = CORPUS_VERSION

    # ---------------------------------------------------------------- building
    def chunks(self, chunker: str) -> list[Chunk]:
        if chunker not in self._chunks:
            self._chunks[chunker] = make_chunks(self.units, chunker)
        return self._chunks[chunker]

    def retriever(self, cfg: RAGConfig) -> Retriever:
        key = (cfg.chunker, cfg.retriever, cfg.embedding_model)
        if key in self._retrievers:
            return self._retrievers[key]
        chunks = self.chunks(cfg.chunker)
        kind = cfg.retriever
        if kind == "bm25":
            r: Retriever = BM25Retriever(chunks)
        elif kind == "lsa":
            r = LSARetriever(chunks)
        elif kind == "dense":
            local = MODELS_DIR / cfg.embedding_model
            model_name = str(local) if local.exists() else cfg.embedding_model
            r = EmbeddingRetriever(chunks, model_name, cache_dir=self.cache_dir / "embeddings")
        elif kind == "hybrid":
            r = HybridRetriever([self._sub(cfg, "bm25"), self._sub(cfg, "dense")])
        elif kind == "hybrid-lsa":
            r = HybridRetriever([self._sub(cfg, "bm25"), self._sub(cfg, "lsa")])
        else:
            raise ValueError(f"Unknown retriever '{kind}'. Options: {RETRIEVERS}")
        self._retrievers[key] = r
        return r

    def _sub(self, cfg: RAGConfig, kind: str) -> Retriever:
        return self.retriever(RAGConfig(chunker=cfg.chunker, retriever=kind, embedding_model=cfg.embedding_model))

    @cached_property
    def reranker(self):
        from .rerank import CrossEncoderReranker

        return CrossEncoderReranker(os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"))

    # ---------------------------------------------------------------- querying
    def search(self, question: str, cfg: RAGConfig, k: int | None = None) -> tuple[list[Hit], list[Chunk]]:
        chunks = self.chunks(cfg.chunker)
        k = k or cfg.k_context
        retriever = self.retriever(cfg)
        if cfg.rerank:
            candidates = retriever.search(question, cfg.k_candidates)
            hits = self.reranker.rerank(question, candidates, chunks, k)
        else:
            hits = retriever.search(question, k)
        return hits, chunks

    def ask(self, question: str, cfg: RAGConfig | None = None) -> Answer:
        cfg = cfg or RAGConfig()
        t0 = time.perf_counter()
        hits, chunks = self.search(question, cfg, cfg.k_context)
        t_retrieval = (time.perf_counter() - t0) * 1000
        context = [chunks[h.index] for h in hits]
        sources = [
            dict(c.to_json(), n=i, score=round(h.score, 4))
            for i, (c, h) in enumerate(zip(context, hits, strict=True), 1)
        ]

        usage: dict = {}
        if isinstance(self.llm, NoLLM):
            ex = extractive_answer(context)
            text, cited, t_gen, invalid = ex.text, ex.cited, 0.0, 0
        elif not context:
            text, cited, t_gen, invalid = REFUSAL, [], 0.0, 0
        else:
            result = self.llm.complete(SYSTEM_PROMPT, build_user_prompt(question, context))
            text, t_gen = result.text, result.latency_ms
            cited = parse_citations(text, len(context))
            invalid = count_invalid_citations(text, len(context))
            usage = {"input_tokens": result.input_tokens, "output_tokens": result.output_tokens}

        return Answer(
            question=question,
            answer=text,
            refused=is_refusal(text),
            citations=[sources[n - 1] for n in cited],
            sources=sources,
            config=asdict(cfg) | {"name": cfg.name},
            llm=self.llm.describe(),
            timings_ms={"retrieval": round(t_retrieval, 1), "generation": round(t_gen, 1)},
            usage=usage,
            invalid_citations=invalid,
        )


def dense_available() -> bool:
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        return False
    return True
