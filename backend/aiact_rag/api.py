"""FastAPI backend used by the Next.js frontend.

GET  /api/health          corpus, model and retriever info
GET  /api/options         chunkers / retrievers available in this install
POST /api/ask             retrieve + generate a cited answer
POST /api/search          retrieval only
GET  /api/provisions/{id} full text of one article / recital / annex
GET  /api/eval/latest     latest evaluation report (data/results/latest.json)
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .chunking import CHUNKERS
from .evaluation import RESULTS_DIR
from .llm import LLMError
from .pipeline import RAGConfig, RAGSystem, dense_available

load_dotenv()

app = FastAPI(title="AI Act RAG", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def get_system() -> RAGSystem:
    return RAGSystem()


def available_retrievers() -> list[str]:
    base = ["bm25", "lsa", "hybrid-lsa"]
    return (base + ["dense", "hybrid"]) if dense_available() else base


def default_retriever() -> str:
    return os.getenv("DEFAULT_RETRIEVER") or ("hybrid" if dense_available() else "bm25")


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    chunker: Literal["structural", "fixed", "unit"] = "structural"
    retriever: str | None = None
    rerank: bool = False
    k: int = Field(default=5, ge=1, le=10)


def _config(req: AskRequest) -> RAGConfig:
    retriever = req.retriever or default_retriever()
    if retriever not in available_retrievers():
        raise HTTPException(400, f"Retriever '{retriever}' is not available. Options: {available_retrievers()}")
    if req.rerank and not dense_available():
        raise HTTPException(400, "Reranking needs the 'dense' extra (sentence-transformers).")
    return RAGConfig(chunker=req.chunker, retriever=retriever, rerank=req.rerank, k_context=req.k)


@app.get("/api/health")
def health() -> dict:
    s = get_system()
    return {
        "status": "ok",
        "corpus_version": s.corpus_version,
        "provisions": len(s.units),
        "llm": s.llm.describe(),
        "dense_available": dense_available(),
    }


@app.get("/api/options")
def options() -> dict:
    return {
        "chunkers": sorted(CHUNKERS),
        "retrievers": available_retrievers(),
        "default_retriever": default_retriever(),
        "rerank_available": dense_available(),
    }


@app.post("/api/ask")
def ask(req: AskRequest) -> dict:
    cfg = _config(req)
    try:
        return get_system().ask(req.question, cfg).to_json()
    except LLMError as e:
        raise HTTPException(503, str(e)) from e


@app.post("/api/search")
def search(req: AskRequest) -> dict:
    cfg = _config(req)
    hits, chunks = get_system().search(req.question, cfg, req.k)
    return {
        "config": cfg.name,
        "results": [dict(chunks[h.index].to_json(), score=round(h.score, 4)) for h in hits],
    }


@app.get("/api/provisions/{unit_id}")
def provision(unit_id: str) -> dict:
    unit = get_system().unit_by_id.get(unit_id)
    if unit is None:
        raise HTTPException(404, f"No provision '{unit_id}'")
    return unit.to_json()


@app.get("/api/eval/latest")
def eval_latest() -> dict:
    path = RESULTS_DIR / "latest.json"
    if not path.exists():
        raise HTTPException(404, "No evaluation results yet. Run: aiact-rag eval")
    report = json.loads(path.read_text(encoding="utf-8"))
    # keep the payload small: per-question rows without long answer texts
    for run in report["runs"]:
        for row in run["per_question"]:
            row.pop("answer", None)
            row.pop("unsupported_claims", None)
    return report
