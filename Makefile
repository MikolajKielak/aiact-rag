# Common tasks. Run from the repo root.
.PHONY: setup setup-full ingest questions test lint eval eval-full api web

setup:            ## backend (offline) + frontend dependencies
	cd backend && pip install -e ".[dev]"
	cd web && npm install

setup-full:       ## + sentence-transformers for dense retrieval and reranking
	cd backend && pip install -e ".[dev,dense]"

ingest:           ## re-download the AI Act from EUR-Lex and parse it
	cd backend && aiact-rag ingest

questions:        ## rebuild data/eval/questions.jsonl from scripts/build_questions.py
	cd backend && python scripts/build_questions.py

test:
	cd backend && pytest -q
	cd web && npm run lint

lint:
	cd backend && ruff check . && ruff format --check .
	cd web && npm run lint

eval:             ## offline grid: BM25 + LSA, no model downloads
	cd backend && aiact-rag eval --grid ../experiments/offline.yaml

eval-full:        ## + embeddings, hybrid, reranking (needs setup-full)
	cd backend && aiact-rag eval --grid ../experiments/full.yaml

api:
	cd backend && aiact-rag serve --reload

web:
	cd web && npm run dev
