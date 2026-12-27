"""Evaluation harness.

Retrieval is scored at the level of *provisions* (units): the ranked chunks are
mapped to their article/recital/annex and de-duplicated. This makes chunking
strategies comparable even though they produce chunks of different sizes.

Retrieval metrics (no LLM needed, free to run):
  hit@k      – is any gold provision in the top k?
  recall@k   – share of gold provisions found in the top k
  MRR        – 1 / rank of the first gold provision
  nDCG@10    – rank-aware quality with binary relevance

Answer metrics (need an LLM; run with --generate):
  key_fact_recall    – share of key-fact groups mentioned in the answer
  citation_hit       – does the answer cite at least one gold provision?
  citation_precision – share of cited sources that are gold provisions
  invalid_citations  – citations to sources that do not exist (hallucinated)
  correct_refusal    – unanswerable questions must be refused, answerable ones not
  faithfulness       – optional LLM-as-judge check that every claim is supported
"""

from __future__ import annotations

import json
import math
import re
import statistics
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from .generate import format_sources
from .llm import BaseLLM, NoLLM
from .pipeline import DATA_DIR, RAGConfig, RAGSystem

QUESTIONS_PATH = DATA_DIR / "eval" / "questions.jsonl"
RESULTS_DIR = DATA_DIR / "results"
K_VALUES = (1, 3, 5, 10)
SPLITS = ("dev", "test")


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #


@dataclass
class Question:
    id: str
    category: str
    question: str
    gold_units: list[str]
    key_facts: list[list[str]]
    answerable: bool
    note: str = ""
    split: str = "dev"  # "dev" for tuning, "test" for final numbers


def load_questions(path: Path = QUESTIONS_PATH) -> list[Question]:
    with path.open(encoding="utf-8") as f:
        return [Question(**json.loads(line)) for line in f if line.strip()]


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #


def normalize(text: str) -> str:
    text = text.lower().replace("’", "'").replace("‘", "'").replace("–", "-").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def contains(haystack: str, needle: str) -> bool:
    h, n = normalize(haystack), normalize(needle)
    return n in h or n.replace(" ", "") in h.replace(" ", "")


def dedupe_units(unit_ids: list[str]) -> list[str]:
    seen: list[str] = []
    for u in unit_ids:
        if u not in seen:
            seen.append(u)
    return seen


def retrieval_metrics(ranked_units: list[str], gold: list[str]) -> dict:
    gold_set = set(gold)
    m: dict[str, float] = {}
    for k in K_VALUES:
        top = set(ranked_units[:k])
        m[f"hit@{k}"] = float(bool(top & gold_set))
        m[f"recall@{k}"] = len(top & gold_set) / len(gold_set)
    rr = 0.0
    for rank, u in enumerate(ranked_units, start=1):
        if u in gold_set:
            rr = 1.0 / rank
            break
    m["mrr"] = rr
    dcg = sum(1.0 / math.log2(i + 2) for i, u in enumerate(ranked_units[:10]) if u in gold_set)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(len(gold_set), 10)))
    m["ndcg@10"] = dcg / idcg if idcg else 0.0
    return m


def key_fact_recall(answer: str, key_facts: list[list[str]]) -> float:
    if not key_facts:
        return 1.0
    hits = sum(any(contains(answer, alt) for alt in group) for group in key_facts)
    return hits / len(key_facts)


JUDGE_SYSTEM = """You check whether an answer is fully supported by the given sources.
Reply with JSON only: {"supported": true|false, "unsupported_claims": ["..."]}.
A claim is unsupported if the sources do not state it. Ignore citation formatting."""


def judge_faithfulness(judge: BaseLLM, answer: str, sources_text: str) -> dict:
    user = f"Sources:\n{sources_text}\n\nAnswer to check:\n{answer}\n\nJSON:"
    res = judge.complete(JUDGE_SYSTEM, user, max_tokens=300)
    match = re.search(r"\{.*\}", res.text, re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = {}
    return {"supported": bool(data.get("supported", False)), "unsupported_claims": data.get("unsupported_claims", [])}


# --------------------------------------------------------------------------- #
# Runner
# --------------------------------------------------------------------------- #


def _mean(values: list[float]) -> float:
    return round(statistics.fmean(values), 4) if values else float("nan")


def bootstrap_ci(values: list[float], n: int = 10_000, seed: int = 0) -> list[float]:
    """95% confidence interval of the mean: resample the questions with replacement
    many times and take the middle 95% of the resulting means."""
    v = np.asarray(values, dtype=float)
    means = v[np.random.default_rng(seed).integers(0, len(v), size=(n, len(v)))].mean(axis=1)
    return [round(float(x), 4) for x in np.percentile(means, [2.5, 97.5])]


def retrieval_summary(rows: list[dict]) -> dict:
    """Mean retrieval metrics over the answerable questions in ``rows``."""
    answerable = [r for r in rows if "mrr" in r]
    s: dict = {"n_questions": len(rows), "n_answerable": len(answerable)}
    for key in [f"hit@{k}" for k in K_VALUES] + [f"recall@{k}" for k in K_VALUES] + ["mrr", "ndcg@10"]:
        s[key] = _mean([r[key] for r in answerable])
    cats: dict[str, list[float]] = {}
    for r in answerable:
        cats.setdefault(r["category"], []).append(r["hit@5"])
    s["hit@5_by_category"] = {c: _mean(v) for c, v in sorted(cats.items())}
    return s


def evaluate_config(
    system: RAGSystem,
    cfg: RAGConfig,
    questions: list[Question],
    generate: bool = False,
    judge: BaseLLM | None = None,
) -> dict:
    per_question = []
    for q in questions:
        row: dict = {
            "id": q.id,
            "split": q.split,
            "category": q.category,
            "question": q.question,
            "gold_units": q.gold_units,
        }
        t0 = time.perf_counter()
        hits, chunks = system.search(q.question, cfg, k=50)
        row["retrieval_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        ranked_units = dedupe_units([chunks[h.index].unit_id for h in hits])
        row["top_units"] = ranked_units[:10]
        if q.answerable:
            row.update(retrieval_metrics(ranked_units, q.gold_units))

        if generate and not isinstance(system.llm, NoLLM):
            ans = system.ask(q.question, cfg)
            cited_units = [c["unit_id"] for c in ans.citations]
            row.update(
                answer=ans.answer,
                refused=ans.refused,
                generation_ms=ans.timings_ms["generation"],
                input_tokens=ans.usage.get("input_tokens"),
                output_tokens=ans.usage.get("output_tokens"),
                invalid_citations=ans.invalid_citations,
                cited_units=cited_units,
                correct_refusal=float(ans.refused != q.answerable),
            )
            if q.answerable:
                gold = set(q.gold_units)
                row["key_fact_recall"] = key_fact_recall(ans.answer, q.key_facts)
                row["citation_hit"] = float(bool(gold & set(cited_units)))
                row["citation_precision"] = (
                    sum(u in gold for u in cited_units) / len(cited_units) if cited_units else 0.0
                )
            if judge is not None and q.answerable and not ans.refused:
                srcs = [chunks_by_id(system, cfg)[s["id"]] for s in ans.sources]
                verdict = judge_faithfulness(judge, ans.answer, format_sources(srcs))
                row["faithful"] = float(verdict["supported"])
                row["unsupported_claims"] = verdict["unsupported_claims"]
        per_question.append(row)

    summary: dict = {"config": cfg.name, **retrieval_summary(per_question)}
    for split in SPLITS:
        rows = [r for r in per_question if r["split"] == split]
        answerable = [r for r in rows if "mrr" in r]
        if answerable:
            summary[split] = retrieval_summary(rows)
            for key in ("hit@5", "mrr"):
                summary[split][f"{key}_ci95"] = bootstrap_ci([r[key] for r in answerable])
    summary["retrieval_ms_p50"] = round(statistics.median(r["retrieval_ms"] for r in per_question), 1)
    if generate and not isinstance(system.llm, NoLLM):
        for key in ["key_fact_recall", "citation_hit", "citation_precision", "faithful"]:
            vals = [r[key] for r in per_question if key in r]
            if vals:
                summary[key] = _mean(vals)
        summary["correct_refusal"] = _mean([r["correct_refusal"] for r in per_question])
        summary["invalid_citations"] = sum(r.get("invalid_citations", 0) for r in per_question)
        gen = [r["generation_ms"] for r in per_question if r.get("generation_ms")]
        summary["generation_ms_p50"] = round(statistics.median(gen), 1) if gen else None
        toks = [(r.get("input_tokens") or 0) + (r.get("output_tokens") or 0) for r in per_question]
        summary["tokens_total"] = sum(toks)
    return {"summary": summary, "config": asdict(cfg), "per_question": per_question}


_CHUNK_INDEX: dict[tuple, dict] = {}


def chunks_by_id(system: RAGSystem, cfg: RAGConfig) -> dict:
    key = (id(system), cfg.chunker)
    if key not in _CHUNK_INDEX:
        _CHUNK_INDEX[key] = {c.id: c for c in system.chunks(cfg.chunker)}
    return _CHUNK_INDEX[key]


def run_experiments(
    system: RAGSystem,
    configs: list[RAGConfig],
    questions: list[Question],
    generate_for: set[str] | None = None,
    judge: BaseLLM | None = None,
    out_dir: Path = RESULTS_DIR,
    log=print,
) -> dict:
    generate_for = generate_for or set()
    runs = []
    for cfg in configs:
        log(f"→ {cfg.name}")
        t0 = time.perf_counter()
        res = evaluate_config(system, cfg, questions, generate=cfg.name in generate_for, judge=judge)
        res["summary"]["eval_seconds"] = round(time.perf_counter() - t0, 1)
        s = res["summary"]
        log(f"  hit@5={s['hit@5']:.3f}  recall@5={s['recall@5']:.3f}  MRR={s['mrr']:.3f}  nDCG@10={s['ndcg@10']:.3f}")
        runs.append(res)

    report = {
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "corpus_version": system.corpus_version,
        "n_questions": len(questions),
        "llm": system.llm.describe(),
        "runs": runs,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    (out_dir / f"run-{stamp}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "latest.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "latest.md").write_text(markdown_report(report), encoding="utf-8")
    return report


def best_run(runs: list[dict]) -> dict:
    """The pipeline with the best MRR on dev. Choosing on test would make its score too optimistic."""
    return max(runs, key=lambda r: r["summary"].get("dev", r["summary"])["mrr"])


def paired_difference(run: dict, baseline: dict, metric: str = "mrr", split: str = "test") -> dict | None:
    """Mean per-question difference with a 95% CI. Both pipelines answer the same
    questions, so comparing them pairwise is more sensitive than comparing two CIs."""
    base = {r["id"]: r[metric] for r in baseline["per_question"] if metric in r and r["split"] == split}
    diffs = [r[metric] - base[r["id"]] for r in run["per_question"] if metric in r and r["id"] in base]
    return {"mean": _mean(diffs), "ci95": bootstrap_ci(diffs)} if diffs else None


def _retrieval_table(runs: list[dict], split: str) -> list[str]:
    lines = [
        "| Config | Hit@1 | Hit@5 [95% CI] | Recall@5 | MRR [95% CI] | nDCG@10 | p50 ms |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in sorted(runs, key=lambda r: -r["summary"][split]["mrr"]):
        s = r["summary"][split]
        hit_lo, hit_hi = s["hit@5_ci95"]
        mrr_lo, mrr_hi = s["mrr_ci95"]
        lines.append(
            f"| {r['summary']['config']} | {s['hit@1']:.3f} | {s['hit@5']:.3f} [{hit_lo:.2f}, {hit_hi:.2f}] | "
            f"{s['recall@5']:.3f} | {s['mrr']:.3f} [{mrr_lo:.2f}, {mrr_hi:.2f}] | {s['ndcg@10']:.3f} | "
            f"{r['summary']['retrieval_ms_p50']} |"
        )
    return lines


def markdown_report(report: dict) -> str:
    lines = [
        "# Evaluation results",
        "",
        f"- Created: {report['created_at']}",
        f"- Corpus: {report['corpus_version']}",
        f"- Questions: {report['n_questions']}",
        f"- LLM: {report['llm']['provider']} / {report['llm']['model']}",
    ]
    ranked = sorted(report["runs"], key=lambda r: -r["summary"]["mrr"])
    best = best_run(report["runs"])
    titles = {"test": "held-out test questions", "dev": "dev questions, used for tuning"}
    for split in ("test", "dev"):
        if split in best["summary"]:
            n = best["summary"][split]["n_answerable"]
            lines += ["", f"## Retrieval: {titles[split]} ({n} answerable)", ""]
            lines += _retrieval_table(report["runs"], split)
    baseline = next((r for r in report["runs"] if r["summary"]["config"] == "structural/bm25"), None)
    if baseline and baseline is not best and (d := paired_difference(best, baseline)):
        lines += [
            "",
            f"Best on dev: **{best['summary']['config']}**. Its test MRR differs from structural/bm25 by "
            f"{d['mean']:+.3f} (95% CI {d['ci95'][0]:+.3f} to {d['ci95'][1]:+.3f}, paired bootstrap).",
        ]
    gen_runs = [r for r in ranked if "key_fact_recall" in r["summary"]]
    if gen_runs:
        lines += [
            "",
            "## Answers",
            "",
            "| Config | Key facts | Citation hit | Citation precision | Correct refusal | Faithful | Invalid cites | p50 gen ms |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for r in gen_runs:
            s = r["summary"]
            faithful = f"{s['faithful']:.3f}" if "faithful" in s else "–"
            lines.append(
                f"| {s['config']} | {s['key_fact_recall']:.3f} | {s['citation_hit']:.3f} | "
                f"{s['citation_precision']:.3f} | {s['correct_refusal']:.3f} | {faithful} | "
                f"{s['invalid_citations']} | {s['generation_ms_p50']} |"
            )
    # Only dev misses are listed: reading test failures would invite tuning on them.
    misses = [q for q in best["per_question"] if q.get("hit@5") == 0.0 and q["split"] == "dev"]
    if misses:
        lines += ["", f"## Dev misses of the best config ({best['summary']['config']}, not in top 5)", ""]
        for q in misses:
            lines.append(
                f"- **{q['id']}** {q['question']} — gold: {', '.join(q['gold_units'])}; got: {', '.join(q['top_units'][:5])}"
            )
    return "\n".join(lines) + "\n"
