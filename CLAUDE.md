# CLAUDE.md

Guidance for Claude Code (and other coding agents) working in this repository.

## What this is

A RAG system over the EU AI Act with an evaluation harness. Python backend (`backend/`, package `aiact_rag`),
Next.js 16 frontend (`web/`). The owner is a student building this as a portfolio project and wants to
**understand every change**, so explain non-obvious decisions briefly and prefer small, reviewable diffs.

## Commands

```bash
# backend (run inside backend/, with the venv active)
pytest -q                                   # all tests, ~3 s, no network needed
ruff check . && ruff format .
aiact-rag eval                              # offline experiment grid, ~10 s
aiact-rag eval --grid ../experiments/full.yaml   # needs the [dense] extra, downloads models once
python scripts/finetune_embeddings.py       # needs [train] and a GPU, ~25 min; saves to data/models/ (not in git)
aiact-rag ask "question" --retriever bm25 --provider none
aiact-rag serve --reload                    # API on :8000

# frontend (inside web/)
npm run dev | npm run lint | npx tsc --noEmit | npm run build
```

## Invariants: do not break these

- `data/eval/questions.jsonl` is generated from `backend/scripts/build_questions.py`. Edit the script, then run
  it. `tests/test_questions.py` checks that the first phrase of every key-fact group appears verbatim in the gold
  provisions. Never weaken that test to make a question pass; fix the question.
- Questions have a `split`. Tune on `dev` only. Never look at individual `test` failures to change the pipeline, and
  quote `test` numbers in README.md. Use the confidence intervals before calling one pipeline better than another.
- Retrieval metrics are computed at **provision level** (unit ids like `art_5`), not chunk level. Keep it that way
  so chunkers stay comparable.
- Any change to chunking, tokenization or retrieval must be followed by `aiact-rag eval`. Report the before/after
  numbers in the PR or commit message, and update the results table in README.md if the best pipeline changes.
- Tests must run offline and without API keys (`LLM_PROVIDER=none`). Use a fake LLM class as in
  `tests/test_evaluation.py`.
- The corpus is the original OJ text (2024). Don't mix in text from other versions without versioning it
  (see roadmap).
- Frontend: this Next.js version has breaking changes from older ones. Read `web/AGENTS.md` and the docs in
  `web/node_modules/next/dist/docs/` before changing framework-level code (config, caching, data fetching).
  `cacheComponents` is on: uncached data access in Server Components must sit inside `<Suspense>`.
- Accessibility is a requirement: labels on every control, visible focus, `aria-live` for async results, and a
  table alternative for every chart.

  

## Code map

- `ingest.py`: EUR-Lex HTML → `Unit` (id, type, label, title, chapter, parts[]). Nested points are indented by
  two spaces per level; chunking relies on that.
- `chunking.py`: `structural` | `fixed` | `unit`. Citations like "Article 5(1), points (a)–(b)".
- `retrieval.py`: `BM25Retriever`, `LSARetriever`, `EmbeddingRetriever` (cached .npy), `HybridRetriever` (RRF).
- `pipeline.py`: `RAGConfig` (frozen) and `RAGSystem` (caches chunkings and indexes per config).
- `generate.py`: system prompt, `[S#]` citation parsing, refusal sentence.
- `evaluation.py`: metrics, `run_experiments`, Markdown report → `data/results/latest.{json,md}`.
- `api.py`: FastAPI; `web/next.config.ts` proxies `/api/*` to it.

## Good next tasks (in rough order)

1. Timeline questions fail on dev (q068–q070): Article 113 loses to recitals with the same dates. Try a small boost
   for articles over recitals, choose it on dev, and measure the effect.
2. Fine-tuning on T5-generated questions did not beat the base model (see `data/results/finetuned.md`). Try questions
   written by an LLM before changing the training setup.
3. Add an ablation option to `RAGConfig` (e.g. `stem: bool`, `include_recitals: bool`) and add the variants to a grid.
4. Run the generation evaluation with Ollama on the best config. Hand-label 20 answers and compare them with
   the LLM judge.
5. Consolidated corpus (CELEX 02024R1689-20260727): new parser path, `corpus_version` per unit, and a diff view.
6. Stream answers (FastAPI `StreamingResponse` + incremental rendering in `AskPanel`).
