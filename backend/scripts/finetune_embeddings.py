"""Fine-tune the embedding model on the AI Act with synthetic questions.

  1. Generate: a T5 model trained on MS MARCO writes questions for every chunk.
  2. Filter:   keep a question only if the cross-encoder ranks its own chunk first
               among the top BM25 + dense candidates ("round-trip" check). Questions
               that also appear in the evaluation set are removed.
  3. Train:    in-batch contrastive loss. Each question should be closer to its own
               chunk than to the other chunks in the batch.
  4. Select:   after every epoch, measure MRR on the DEV questions and keep the best
               epoch (epoch 0 = the model before training). Test is never used here.

Usage (inside backend/, needs the [train] extra; a GPU is strongly recommended):
  python scripts/finetune_embeddings.py --epochs 8
  aiact-rag eval --grid ../experiments/finetuned.yaml
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from sentence_transformers import CrossEncoder, SentenceTransformer

from aiact_rag.evaluation import evaluate_config, load_questions, normalize
from aiact_rag.llm import NoLLM
from aiact_rag.pipeline import DATA_DIR, RAGConfig, RAGSystem
from aiact_rag.rerank import DEFAULT_RERANKER
from aiact_rag.retrieval import QUERY_PREFIXES, EmbeddingRetriever

BASE_MODEL = "BAAI/bge-small-en-v1.5"
GENERATOR = "BeIR/query-gen-msmarco-t5-base-v1"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def generate_questions(chunks, per_chunk: int, seed: int) -> list[dict]:
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    torch.manual_seed(seed)
    tok = AutoTokenizer.from_pretrained(GENERATOR)
    model = AutoModelForSeq2SeqLM.from_pretrained(GENERATOR).to(DEVICE).eval()
    pairs = []
    for start in range(0, len(chunks), 16):
        batch = chunks[start : start + 16]
        enc = tok([c.text for c in batch], truncation=True, max_length=384, padding=True, return_tensors="pt")
        with torch.no_grad():
            out = model.generate(
                **enc.to(DEVICE), max_length=48, do_sample=True, top_p=0.95, num_return_sequences=per_chunk
            )
        for i, text in enumerate(tok.batch_decode(out, skip_special_tokens=True)):
            pairs.append({"question": text.strip(), "chunk_id": batch[i // per_chunk].id})
        print(f"\rgenerated {len(pairs)} questions", end="", flush=True)
    print()
    return pairs


def filter_questions(pairs: list[dict], system: RAGSystem, chunks, seen: set[str]) -> list[dict]:
    """Keep questions that lead back to their own chunk; drop duplicates and evaluation questions."""
    reranker = CrossEncoder(DEFAULT_RERANKER)
    retriever = system.retriever(RAGConfig(retriever="hybrid", embedding_model=BASE_MODEL))
    kept, seen = [], set(seen)
    for p in pairs:
        key = normalize(p["question"]).rstrip("?. ")
        if key in seen or len(key.split()) < 3:
            continue
        seen.add(key)
        candidates = [chunks[h.index] for h in retriever.search(p["question"], 20)]
        scores = reranker.predict([(p["question"], c.text) for c in candidates], show_progress_bar=False)
        if candidates[int(scores.argmax())].id == p["chunk_id"]:
            kept.append(p)
    return kept


def embed(model: SentenceTransformer, texts: list[str]) -> torch.Tensor:
    features = {k: v.to(DEVICE) for k, v in model.tokenize(texts).items() if hasattr(v, "to")}
    return F.normalize(model(features)["sentence_embedding"], dim=-1)


def dev_scores(model: SentenceTransformer, system: RAGSystem, questions) -> dict:
    """Score the model as a plain dense retriever on the dev questions."""
    model.eval()
    cfg = RAGConfig(retriever="dense", embedding_model=BASE_MODEL)
    key = (cfg.chunker, cfg.retriever, cfg.embedding_model)
    system._retrievers[key] = EmbeddingRetriever(system.chunks(cfg.chunker), BASE_MODEL, model=model)
    s = evaluate_config(system, cfg, questions)["summary"]
    return {k: s[k] for k in ("hit@1", "hit@5", "mrr", "ndcg@10")}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--temperature", type=float, default=0.05)
    ap.add_argument("--per-chunk", type=int, default=6, help="questions generated per chunk")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=DATA_DIR / "models" / "bge-small-aiact")
    ap.add_argument("--log", type=Path, default=DATA_DIR / "results" / "finetune.json")
    args = ap.parse_args()

    random.seed(args.seed)
    system = RAGSystem(llm=NoLLM())
    chunks = system.chunks("structural")
    by_id = {c.id: c for c in chunks}
    questions = load_questions()
    dev = [q for q in questions if q.split == "dev"]

    # Steps 1 and 2 are slow, so their result is cached.
    pairs_path = DATA_DIR / "cache" / f"synthetic-{args.per_chunk}-{args.seed}.jsonl"
    if pairs_path.exists():
        pairs = [json.loads(line) for line in pairs_path.read_text(encoding="utf-8").splitlines()]
    else:
        raw = generate_questions(chunks, args.per_chunk, args.seed)
        pairs = filter_questions(raw, system, chunks, {normalize(q.question).rstrip("?. ") for q in questions})
        print(f"kept {len(pairs)} of {len(raw)} questions")
        pairs_path.parent.mkdir(parents=True, exist_ok=True)
        pairs_path.write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in pairs), encoding="utf-8")

    torch.manual_seed(args.seed)
    model = SentenceTransformer(BASE_MODEL, device=DEVICE)
    model.max_seq_length = 384  # fits 6 GB of GPU memory
    prefix = QUERY_PREFIXES[BASE_MODEL]
    model.prompts = {"query": prefix}  # saved with the model, so EmbeddingRetriever can read it
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = args.epochs * (len(pairs) // args.batch_size)
    warmup = max(1, steps // 10)
    schedule = torch.optim.lr_scheduler.LambdaLR(
        optimizer, lambda i: min((i + 1) / warmup, max(0.0, (steps - i) / max(1, steps - warmup)))
    )
    scaler = torch.amp.GradScaler(DEVICE, enabled=DEVICE == "cuda")

    history = [{"epoch": 0, "loss": None, "dev": dev_scores(model, system, dev)}]
    best = history[0]
    print(f"epoch 0 (base model): {best['dev']}")
    for epoch in range(1, args.epochs + 1):
        model.train()
        random.shuffle(pairs)
        losses, t0 = [], time.perf_counter()
        for start in range(0, len(pairs) - args.batch_size + 1, args.batch_size):
            batch = pairs[start : start + args.batch_size]
            with torch.autocast(DEVICE, dtype=torch.float16, enabled=DEVICE == "cuda"):
                q = embed(model, [prefix + p["question"] for p in batch])
                d = embed(model, [by_id[p["chunk_id"]].text for p in batch])
            scores = q.float() @ d.float().T / args.temperature
            # Another chunk of the same provision is not a wrong answer: don't push it away.
            units = [by_id[p["chunk_id"]].unit_id for p in batch]
            same = torch.tensor([[a == b for b in units] for a in units], device=DEVICE)
            same.fill_diagonal_(False)
            loss = F.cross_entropy(scores.masked_fill(same, -1e4), torch.arange(len(batch), device=DEVICE))
            optimizer.zero_grad()
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            schedule.step()
            losses.append(loss.item())
        row = {"epoch": epoch, "loss": round(sum(losses) / len(losses), 4), "dev": dev_scores(model, system, dev)}
        history.append(row)
        print(f"epoch {epoch}: loss {row['loss']:.4f}  dev {row['dev']}  ({time.perf_counter() - t0:.0f}s)")
        if row["dev"]["mrr"] > best["dev"]["mrr"]:
            best = row
            model.save(str(args.out))

    settings = {k: v for k, v in vars(args).items() if k not in {"out", "log"}}
    report = {
        "base_model": BASE_MODEL,
        "question_generator": GENERATOR,
        "n_training_questions": len(pairs),
        "settings": settings,
        "best_epoch": best["epoch"],
        "history": history,
    }
    args.log.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"best epoch on dev: {best['epoch']}" + (f", saved to {args.out}" if best["epoch"] else " (nothing saved)"))


if __name__ == "__main__":
    main()
