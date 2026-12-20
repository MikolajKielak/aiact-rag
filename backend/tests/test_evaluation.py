import math

from aiact_rag.evaluation import evaluate_config, key_fact_recall, load_questions, retrieval_metrics
from aiact_rag.llm import BaseLLM, LLMResult
from aiact_rag.pipeline import RAGConfig, RAGSystem


def test_retrieval_metrics():
    m = retrieval_metrics(["art_1", "art_5", "art_99"], ["art_5"])
    assert m["hit@1"] == 0 and m["hit@3"] == 1 and m["mrr"] == 0.5
    assert math.isclose(m["ndcg@10"], 1 / math.log2(3))


def test_key_fact_recall_any_of_and_normalisation():
    facts = [["35 000 000", "35 million"], ["7 %", "7%"]]
    assert key_fact_recall("up to EUR 35 million or 7% of turnover", facts) == 1.0
    assert key_fact_recall("up to EUR 35000000", facts) == 0.5


class FakeLLM(BaseLLM):
    provider, model = "fake", "fake-1"

    def complete(self, system, user, max_tokens=600):
        return LLMResult(
            text="Answer based on the first source [S1].", model=self.model, input_tokens=10, output_tokens=5
        )


def test_generation_metrics_with_fake_llm(corpus):
    system = RAGSystem(units=corpus, llm=FakeLLM())
    questions = [q for q in load_questions() if q.id in {"q060", "q072"}]  # fines + unanswerable
    res = evaluate_config(system, RAGConfig(chunker="structural", retriever="bm25"), questions, generate=True)
    s = res["summary"]
    assert s["n_questions"] == 2 and s["tokens_total"] == 30
    assert 0 <= s["citation_precision"] <= 1
    assert s["correct_refusal"] == 0.5  # answered the unanswerable question -> wrong
