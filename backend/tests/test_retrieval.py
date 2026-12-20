from aiact_rag.chunking import make_chunks
from aiact_rag.retrieval import BM25Retriever, Hit, LSARetriever, reciprocal_rank_fusion, tokenize


def test_tokenize_drops_stopwords_keeps_hyphenated():
    assert tokenize("The high-risk AI system shall be", stem=False) == ["high-risk", "ai", "system"]


def test_stemming_matches_word_forms():
    assert tokenize("prohibited practices") == tokenize("prohibit practice")


def test_bm25_finds_penalties(corpus):
    chunks = make_chunks(corpus, "structural")
    hits = BM25Retriever(chunks).search("administrative fines prohibited AI practices turnover", 5)
    assert "art_99" in {chunks[h.index].unit_id for h in hits}


def test_lsa_returns_k_sorted(corpus):
    chunks = make_chunks(corpus, "unit")
    hits = LSARetriever(chunks, dim=64).search("emotion recognition at work", 7)
    assert len(hits) == 7 and all(a.score >= b.score for a, b in zip(hits, hits[1:], strict=False))


def test_rrf_rewards_agreement():
    a = [Hit(1, 9), Hit(2, 8), Hit(3, 7)]
    b = [Hit(2, 0.9), Hit(3, 0.8), Hit(1, 0.1)]
    fused = reciprocal_rank_fusion([a, b], k=60)
    assert fused[0].index == 2  # ranked 2nd and 1st beats 1st and 3rd
