"""Dense retrieval and reranking, tested with a fake sentence-transformers module
so the tests run offline. (Real models are exercised by experiments/full.yaml.)"""

import sys
import types

import numpy as np
import pytest

from aiact_rag.chunking import make_chunks
from aiact_rag.pipeline import RAGConfig, RAGSystem
from aiact_rag.retrieval import EmbeddingRetriever


class FakeSentenceTransformer:
    calls = 0

    def __init__(self, name):
        self.name = name

    def encode(self, texts, normalize_embeddings=True, **_):
        FakeSentenceTransformer.calls += 1
        # bag-of-letters vectors: deterministic and good enough to rank by overlap
        vecs = np.array([[t.lower().count(c) for c in "abcdefghijklmnopqrstuvwxyz"] for t in texts], dtype=np.float32)
        return vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9)


class FakeCrossEncoder:
    def __init__(self, name):
        self.name = name

    def predict(self, pairs):
        return [len(set(q.lower().split()) & set(p.lower().split())) for q, p in pairs]


@pytest.fixture
def fake_st(monkeypatch):
    mod = types.ModuleType("sentence_transformers")
    mod.SentenceTransformer = FakeSentenceTransformer
    mod.CrossEncoder = FakeCrossEncoder
    monkeypatch.setitem(sys.modules, "sentence_transformers", mod)
    FakeSentenceTransformer.calls = 0
    return mod


def test_embeddings_are_cached_on_disk(fake_st, corpus, tmp_path):
    cfg = RAGConfig(chunker="unit", retriever="dense", embedding_model="BAAI/bge-small-en-v1.5")
    RAGSystem(units=corpus, cache_dir=tmp_path).search("fines", cfg)
    first = FakeSentenceTransformer.calls  # corpus + query
    assert list((tmp_path / "embeddings").glob("BAAI__bge-small-en-v1.5-*.npy"))
    RAGSystem(units=corpus, cache_dir=tmp_path).search("fines", cfg)
    assert FakeSentenceTransformer.calls == first + 1  # only the query was encoded again


def test_config_name_shows_a_non_default_embedding_model():
    assert RAGConfig(retriever="dense").name == "structural/dense"
    assert RAGConfig(retriever="dense", embedding_model="my-model").name == "structural/dense[my-model]"
    assert RAGConfig(retriever="bm25", embedding_model="my-model").name == "structural/bm25"  # model not used


def test_fine_tuned_model_uses_its_saved_query_prefix(fake_st, corpus):
    model = FakeSentenceTransformer("local")
    model.prompts = {"query": "search: "}
    assert EmbeddingRetriever(make_chunks(corpus, "unit"), "local", model=model).query_prefix == "search: "


def test_hybrid_and_rerank_pipeline(fake_st, corpus, tmp_path):
    system = RAGSystem(units=corpus, cache_dir=tmp_path)
    cfg = RAGConfig(chunker="structural", retriever="hybrid", rerank=True, k_candidates=20, k_context=5)
    hits, chunks = system.search("administrative fines for prohibited AI practices", cfg)
    assert len(hits) == 5
    assert all(a.score >= b.score for a, b in zip(hits, hits[1:], strict=False))  # sorted by reranker score
    answer = system.ask("administrative fines for prohibited AI practices", cfg)
    assert answer.config["name"] == "structural/hybrid+rerank"
