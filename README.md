# AI Act RAG

**Ask questions about the EU AI Act and get answers that cite the exact article, with a measured, reproducible evaluation of how well retrieval works.**

Python · FastAPI · scikit-learn · sentence-transformers · Next.js 16 · React 19 · TypeScript · Tailwind CSS 4

![Evaluation dashboard](docs/screenshots/results.png)

Most RAG demos show that something *runs*. This project focuses on whether it *works*: a set of 259 questions, each linked to the provisions that answer it, scores every combination of chunking strategy and retriever. The web app shows the results and the questions the system still gets wrong.

## Features

![Ask page in extractive mode](docs/screenshots/ask.png)

- **Structure-aware ingestion.** The official EUR-Lex HTML is parsed into 306 provisions (113 articles, 180 recitals, 13 annexes). Each keeps its official anchor, so every answer links to the exact paragraph on EUR-Lex.
- **Three chunking strategies:**
  - *structural*: one chunk per paragraph or annex point, with precise citations such as `Article 5(1)` or `Article 3, point (4)`
  - *fixed*: 200-word windows
  - *unit*: whole provisions
- **Four retrievers:**
  - BM25 (keyword search)
  - LSA (an offline "dense" baseline)
  - sentence-transformer embeddings
  - a hybrid that combines rankings with Reciprocal Rank Fusion

  An optional cross-encoder reranks the top candidates.
- **Grounded answers.** The LLM sees numbered sources and must cite them (`[S2]`). If the sources don't answer the question, it has to say so. Citations to sources that don't exist are detected and flagged in the UI.
- **Works with any model, or none:**
  - Ollama (local and free)
  - any OpenAI-compatible API
  - Anthropic
  - an *extractive* mode with no LLM at all
- **Evaluation harness:**
  - retrieval metrics: Hit@k, Recall@k, MRR, nDCG@10
  - answer metrics: key-fact recall, citation accuracy, correct refusals on unanswerable questions, optional LLM-as-judge faithfulness check
  - latency and token counts
- **Accessible web UI:** semantic HTML, keyboard navigation, live regions for answers, a focusable chart with a table alternative, and light and dark themes.

## Results so far

The evaluation set has 259 questions in two splits:

- **dev** (76 questions, 71 answerable): used to make decisions such as stemming and chunking.
- **test** (183 questions, 171 answerable): added later and never used for tuning. These are the numbers to quote.

Results on the **test** split, with 95% bootstrap confidence intervals:

| Pipeline | Hit@1 | Hit@5 [95% CI] | MRR [95% CI] | nDCG@10 |
|---|---|---|---|---|
| **structural / hybrid + rerank** | **0.708** | **0.901** [0.85, 0.94] | **0.797** [0.75, 0.85] | **0.829** |
| fixed / hybrid + rerank | 0.544 | 0.883 [0.83, 0.93] | 0.693 [0.64, 0.75] | 0.746 |
| structural / hybrid | 0.520 | 0.871 [0.82, 0.92] | 0.664 [0.61, 0.72] | 0.719 |
| structural / dense | 0.532 | 0.813 [0.75, 0.87] | 0.664 [0.61, 0.72] | 0.715 |
| structural / BM25 | 0.468 | 0.784 [0.72, 0.84] | 0.610 [0.55, 0.67] | 0.673 |
| fixed / BM25 | 0.415 | 0.813 [0.75, 0.87] | 0.581 [0.52, 0.64] | 0.644 |
| unit / BM25 | 0.363 | 0.702 [0.63, 0.77] | 0.513 [0.46, 0.57] | 0.582 |

*Hybrid* is BM25 plus `bge-small-en-v1.5` embeddings; *rerank* adds a MiniLM cross-encoder.

What the numbers show:

1. **Hybrid search with reranking clearly wins.** Compared with BM25 on the same chunks, it finds the right provision in the top 5 for 90% of unseen questions instead of 78%. MRR rises by 0.187 (95% CI 0.134 to 0.242, paired bootstrap). The price is about 200 ms per question on a GTX 1060, against under 1 ms for BM25.
2. **Structure-aware chunks rank best.** With the best retriever, structural chunks beat fixed windows on Hit@1 (0.71 against 0.54). Hit@5 is similar.
3. **Fine-tuning the embeddings did not help.** I trained `bge-small` for 8 epochs on 1,704 synthetic questions. The training loss fell from 0.57 to 0.06, but dev MRR peaked after one epoch. On test, that model is no better than the original: MRR changes by −0.003 (95% CI −0.040 to +0.034). Short, search-style synthetic questions are probably too different from real ones. See [`data/results/finetuned.md`](data/results/finetuned.md).
4. **A held-out split changes the conclusions.** BM25 scored Hit@5 0.845 on the dev questions it was tuned on, but 0.784 on test. Fine-tuning also looked useful on dev (MRR +0.02) and was not.
5. **Small fixes found on dev:** stemming raised structural/BM25 Hit@5 from 0.789 to 0.831, and giving each Article 3 definition its own chunk raised it to 0.845.

Questions about dates ("From when does the AI Act apply?", Article 113) still fail on dev: the matching recitals rank higher.

The full report is in [`data/results/latest.md`](data/results/latest.md) and on the dashboard at `/results`.

## Architecture

```mermaid
flowchart LR
    A[EUR-Lex HTML] -->|ingest.py| B[306 provisions<br/>units.jsonl]
    B -->|chunking.py| C[structural / fixed / unit chunks]
    C --> D[BM25]
    C --> E[Embeddings]
    D & E -->|RRF| F[Hybrid ranking]
    F -->|optional| G[Cross-encoder rerank]
    G --> H[LLM with numbered sources]
    H --> I[Answer + validated citations]
    Q[259 gold questions] -->|evaluation.py| J[Metrics per pipeline<br/>latest.json]
    J --> K[FastAPI]
    I --> K
    K --> L[Next.js UI]
```

```
backend/
  aiact_rag/
    ingest.py        EUR-Lex HTML → provisions (articles, recitals, annexes)
    chunking.py      structural / fixed / unit chunking with citations
    retrieval.py     BM25, LSA, embeddings, Reciprocal Rank Fusion
    rerank.py        cross-encoder reranking
    llm.py           Ollama / OpenAI-compatible / Anthropic / none
    generate.py      prompt, citation parsing, refusals
    pipeline.py      ties it together; caches indexes across configs
    evaluation.py    metrics, experiment runner, Markdown report
    api.py           FastAPI endpoints
    cli.py           aiact-rag ingest | ask | eval | serve
  scripts/build_questions.py   the evaluation set (source of truth)
  scripts/finetune_embeddings.py   synthetic questions + contrastive fine-tuning
  tests/                       pytest suite
web/                 Next.js App Router frontend
experiments/         experiment grids (YAML)
data/
  processed/units.jsonl   parsed corpus
  eval/questions.jsonl    259 questions (dev + test) with gold provisions and key facts
  results/latest.*        latest evaluation report
```

## Quick start

You need Python 3.11+ and Node 20+. Ollama is optional.

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev,dense]"      # drop ",dense" for the lightweight offline install
cp ../.env.example ../.env
aiact-rag serve                    # http://127.0.0.1:8000/docs

# 2. Frontend (new terminal)
cd web
npm install
npm run dev                        # http://localhost:3000
```

The parsed corpus is included, so `ingest` is optional. Run `aiact-rag ingest` to re-download it from EUR-Lex and parse it again.

### Getting written answers (free, local)

Without an LLM the app runs in extractive mode and shows the best passages. For written answers:

```bash
# install Ollama from https://ollama.com, then:
ollama pull llama3.2:3b
# in .env:  LLM_PROVIDER=ollama
```

Any OpenAI-compatible API also works. Set `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, `LLM_MODEL` and optionally `OPENAI_BASE_URL`. For Claude, set `LLM_PROVIDER=anthropic`.

### Running the evaluation

```bash
cd backend
aiact-rag eval                                         # offline grid, no models, about 10 s
aiact-rag eval --grid ../experiments/full.yaml         # + embeddings, hybrid, reranking
python scripts/finetune_embeddings.py                  # optional: needs the [train] extra and a GPU
aiact-rag eval --grid ../experiments/finetuned.yaml    # base vs. fine-tuned embeddings
aiact-rag eval --grid ../experiments/full.yaml \
  --generate structural/hybrid+rerank --judge          # + answer quality (uses the LLM)
```

Results go to `data/results/latest.json` (read by the dashboard) and `latest.md`.

### Tests

```bash
cd backend && pytest && ruff check .
cd web && npm run lint && npm run build
```

The test suite includes a check that every key fact in the answer key appears verbatim in the provision it is attributed to, so the gold set stays grounded in the legal text.

## Design decisions

- **Provision-level metrics.** Chunks of different sizes can't be compared directly, so retrieved chunks are mapped to their article, recital or annex and de-duplicated before scoring.
- **Reciprocal Rank Fusion for hybrid search.** BM25 and cosine scores are on different scales. RRF uses only ranks, so it needs no tuning.
- **Extractive fallback.** The app and the evaluation work without any model or API key, so CI can run the whole pipeline. A model is an upgrade, not a requirement.
- **Server vs. client rendering.** Page shells and *How it works* are prerendered static HTML. The question form is a Client Component because it holds state. The evaluation dashboard is an async Server Component: it fetches results on the server at request time and streams in behind `<Suspense>` (Partial Prerendering), so no results JSON is shipped to the browser. The browser only calls `/api/*`, which Next.js proxies to FastAPI, so there's no CORS setup and no backend URL in client code.
- **Citation validation.** Citation markers are parsed and checked against the sources the model actually received. Invalid citations are counted in the evaluation and highlighted in the UI.

## Limitations

- **The corpus is the original text** published in the Official Journal on 12 July 2024. The Act has been amended since (Regulation (EU) 2026/1744), so dates and some obligations may differ from the law in force today. Moving to the consolidated text is on the roadmap.
- **The test set is still small**, so differences of a few points between pipelines are within the confidence intervals. The test questions were drafted with an AI assistant from the legal text; every key fact is checked automatically against the Act, but a full human review is still pending.
- **This is not legal advice.**

## Roadmap

- [x] Run the full grid (dense, hybrid, rerank) and publish the numbers
- [x] Fine-tune the embedding model and compare it with the base model on held-out questions
- [ ] Try fine-tuning on questions written by an LLM, which should look more like real ones
- [x] Index each Article 3 definition separately
- [ ] Fix timeline questions: Article 113 loses to the recitals that mention the same dates
- [ ] Ingest the consolidated version (CELEX `02024R1689-20260727`) and add a "what changed" view
- [ ] Generation evaluation with two local models (e.g. Llama 3.2 3B vs. Qwen3) and an LLM-as-judge agreement check against my own labels on 20 answers
- [ ] Stream answers token by token
- [ ] Deploy: API on a small container host, frontend on Vercel

## How I used AI

*Draft: edit this so it accurately describes what you did.*

I built this project with an AI coding assistant (Claude). It wrote the first version of the code from my specification. I then:

- read and tested every module
- checked each question and key fact in the evaluation set against the legal text myself
- ran the experiments, and made the design decisions described above

Things the assistant got wrong that I caught:

- *(list examples here, e.g. a parsing bug, a wrong citation format)*

## License and data

Code: MIT (see `LICENSE`). The legal text is © European Union, from [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng). It is reused under Commission Decision 2011/833/EU (see `NOTICE`). Only the Official Journal version is authentic.
