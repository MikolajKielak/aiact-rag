"""Retrievers: BM25 (keyword), LSA (offline dense baseline), sentence-transformer
embeddings (dense), and a hybrid that fuses rankings with Reciprocal Rank Fusion.

Every retriever exposes ``search(query, k) -> list[Hit]`` over the same list of
chunks, so they can be swapped and compared in experiments.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np
import snowballstemmer
from scipy import sparse

from .chunking import Chunk

TOKEN = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
STOPWORDS = frozenset(
    """a an and are as at be been by for from has have in into is it its of on or
    that the their them they this those to was were which will with shall such
    any other may where under within than these""".split()
)


_STEMMER = snowballstemmer.stemmer("english")


@lru_cache(maxsize=50_000)
def _stem(token: str) -> str:
    return _STEMMER.stemWord(token)


def tokenize(text: str, stem: bool = True) -> list[str]:
    """Lowercase, drop stopwords and (by default) stem, so that "prohibited"
    matches "prohibition" and "practice" matches "practices"."""
    tokens = [t for t in TOKEN.findall(text.lower()) if t not in STOPWORDS]
    return [_stem(t) for t in tokens] if stem else tokens


@dataclass
class Hit:
    index: int  # position in the chunk list
    score: float


class Retriever(Protocol):
    name: str

    def search(self, query: str, k: int = 10) -> list[Hit]: ...


def _top_k(scores: np.ndarray, k: int) -> list[Hit]:
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    idx = idx[np.argsort(-scores[idx])]
    return [Hit(int(i), float(scores[i])) for i in idx]


# --------------------------------------------------------------------------- #
# BM25
# --------------------------------------------------------------------------- #


class BM25Retriever:
    """Okapi BM25 with a precomputed sparse weight matrix (fast for ~1k chunks)."""

    name = "bm25"

    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        docs = [tokenize(c.text) for c in chunks]
        self.vocab: dict[str, int] = {}
        rows, cols, vals = [], [], []
        for d, toks in enumerate(docs):
            counts: dict[int, int] = {}
            for t in toks:
                j = self.vocab.setdefault(t, len(self.vocab))
                counts[j] = counts.get(j, 0) + 1
            for j, c in counts.items():
                rows.append(d)
                cols.append(j)
                vals.append(c)
        tf = sparse.csr_matrix((vals, (rows, cols)), shape=(len(docs), len(self.vocab)), dtype=np.float32)
        dl = np.array([len(t) for t in docs], dtype=np.float32)
        avgdl = float(dl.mean()) if len(dl) else 1.0
        df = np.bincount(tf.indices, minlength=len(self.vocab))
        n = len(docs)
        self.idf = np.log(1 + (n - df + 0.5) / (df + 0.5)).astype(np.float32)
        # BM25 term weight for every (doc, term) pair with tf > 0
        tf = tf.tocoo()
        norm = k1 * (1 - b + b * dl[tf.row] / avgdl)
        w = self.idf[tf.col] * tf.data * (k1 + 1) / (tf.data + norm)
        self.weights = sparse.csc_matrix((w, (tf.row, tf.col)), shape=tf.shape)

    def scores(self, query: str) -> np.ndarray:
        ids = [self.vocab[t] for t in tokenize(query) if t in self.vocab]
        if not ids:
            return np.zeros(self.weights.shape[0], dtype=np.float32)
        return np.asarray(self.weights[:, ids].sum(axis=1)).ravel()

    def search(self, query: str, k: int = 10) -> list[Hit]:
        return _top_k(self.scores(query), k)


# --------------------------------------------------------------------------- #
# Dense retrievers
# --------------------------------------------------------------------------- #


class _DenseBase:
    name = "dense"
    matrix: np.ndarray  # (n_chunks, dim), L2-normalised

    def encode_query(self, query: str) -> np.ndarray:  # pragma: no cover - abstract
        raise NotImplementedError

    def search(self, query: str, k: int = 10) -> list[Hit]:
        q = self.encode_query(query)
        return _top_k(self.matrix @ q, k)


class LSARetriever(_DenseBase):
    """TF-IDF + truncated SVD (latent semantic analysis).

    A classic, fully offline "dense" baseline: no model download needed, so the
    whole pipeline (and CI) runs anywhere.
    """

    name = "lsa"

    def __init__(self, chunks: list[Chunk], dim: int = 256, seed: int = 0):
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None, sublinear_tf=True)
        tfidf = self.vectorizer.fit_transform([c.text for c in chunks])
        dim = max(2, min(dim, tfidf.shape[1] - 1, tfidf.shape[0] - 1))
        self.svd = TruncatedSVD(n_components=dim, random_state=seed)
        m = self.svd.fit_transform(tfidf)
        self.matrix = m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-12)

    def encode_query(self, query: str) -> np.ndarray:
        q = self.svd.transform(self.vectorizer.transform([query]))[0]
        return q / (np.linalg.norm(q) + 1e-12)


# Models trained with an instruction prefix for queries (see their model cards).
QUERY_PREFIXES = {
    "BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: ",
    "BAAI/bge-base-en-v1.5": "Represent this sentence for searching relevant passages: ",
    "intfloat/e5-small-v2": "query: ",
    "intfloat/e5-base-v2": "query: ",
}
PASSAGE_PREFIXES = {"intfloat/e5-small-v2": "passage: ", "intfloat/e5-base-v2": "passage: "}


class EmbeddingRetriever(_DenseBase):
    """Sentence-transformer embeddings with an on-disk cache.

    Embeddings are cached per (model, chunk texts) hash, so changing the chunker
    or the model re-embeds automatically and nothing is recomputed otherwise.
    """

    name = "dense"

    def __init__(
        self,
        chunks: list[Chunk],
        model_name: str,
        cache_dir: Path | None = None,
        batch_size: int = 32,
        model=None,  # an already loaded model, e.g. one that is being fine-tuned
    ):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:  # pragma: no cover - depends on optional extra
            raise RuntimeError("Dense retrieval needs the optional 'dense' extra: pip install -e '.[dense]'") from e

        self.model_name = model_name
        self.model = model if model is not None else SentenceTransformer(model_name)
        # Fine-tuned models store their query prefix as a prompt in the model folder.
        saved_prompts = getattr(self.model, "prompts", None) or {}
        self.query_prefix = QUERY_PREFIXES.get(model_name) or saved_prompts.get("query") or ""
        passage_prefix = PASSAGE_PREFIXES.get(model_name, "")
        texts = [passage_prefix + c.text for c in chunks]

        cache_file = None
        if cache_dir is not None:
            # A local model can be retrained under the same path, so its timestamp is part of the key.
            weights = Path(model_name) / "model.safetensors"
            version = str(weights.stat().st_mtime_ns) if weights.exists() else ""
            digest = hashlib.sha256(("\x1e".join(texts) + model_name + version).encode()).hexdigest()[:16]
            slug = Path(model_name).name if weights.exists() else model_name.replace("/", "__")
            cache_file = Path(cache_dir) / f"{slug}-{digest}.npy"
            if cache_file.exists():
                self.matrix = np.load(cache_file)
                return

        m = self.model.encode(texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=model is None)
        self.matrix = np.asarray(m, dtype=np.float32)
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            np.save(cache_file, self.matrix)

    def encode_query(self, query: str) -> np.ndarray:
        q = self.model.encode([self.query_prefix + query], normalize_embeddings=True, show_progress_bar=False)[0]
        return np.asarray(q, dtype=np.float32)


# --------------------------------------------------------------------------- #
# Hybrid
# --------------------------------------------------------------------------- #


def reciprocal_rank_fusion(rankings: list[list[Hit]], k: int = 60) -> list[Hit]:
    """Fuse ranked lists: score(d) = sum over lists of 1 / (k + rank(d)).

    RRF ignores raw scores, which live on different scales for BM25 and cosine
    similarity, and only uses ranks (Cormack et al., 2009).
    """
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            fused[hit.index] = fused.get(hit.index, 0.0) + 1.0 / (k + rank)
    return [Hit(i, s) for i, s in sorted(fused.items(), key=lambda x: -x[1])]


class HybridRetriever:
    def __init__(self, retrievers: list[Retriever], depth: int = 50, rrf_k: int = 60):
        self.retrievers = retrievers
        self.depth = depth
        self.rrf_k = rrf_k
        self.name = "hybrid(" + "+".join(r.name for r in retrievers) + ")"

    def search(self, query: str, k: int = 10) -> list[Hit]:
        rankings = [r.search(query, self.depth) for r in self.retrievers]
        return reciprocal_rank_fusion(rankings, self.rrf_k)[:k]
