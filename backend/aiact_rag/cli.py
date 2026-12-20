"""Command line interface: ingest, ask, eval, serve.

Examples:
  aiact-rag ingest
  aiact-rag ask "What are the fines for prohibited AI practices?"
  aiact-rag eval --grid ../experiments/offline.yaml
  aiact-rag eval --grid ../experiments/full.yaml --generate structural/hybrid+rerank
  aiact-rag serve
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import textwrap
from pathlib import Path

from dotenv import load_dotenv


def _use_utf8_output() -> None:
    """Piped output on Windows defaults to a legacy encoding (e.g. cp1252) that
    cannot represent every character we print, such as "→", and would crash."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")


def _load_grid(path: Path):
    import yaml

    from .pipeline import RAGConfig

    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    defaults = spec.get("defaults", {})
    return [RAGConfig(**(defaults | exp)) for exp in spec["experiments"]]


def cmd_ingest(args) -> None:
    from .ingest import ingest
    from .pipeline import DATA_DIR, UNITS_PATH

    units = ingest(Path(args.html) if args.html else None, UNITS_PATH, DATA_DIR / "raw")
    counts: dict[str, int] = {}
    for u in units:
        counts[u.type] = counts.get(u.type, 0) + 1
    print(f"Parsed {len(units)} provisions {counts} -> {UNITS_PATH}")


def cmd_ask(args) -> None:
    from .llm import make_llm
    from .pipeline import RAGConfig, RAGSystem

    system = RAGSystem(llm=make_llm(args.provider, args.model))
    cfg = RAGConfig(chunker=args.chunker, retriever=args.retriever, rerank=args.rerank, k_context=args.k)
    ans = system.ask(args.question, cfg)
    if args.json:
        print(json.dumps(ans.to_json(), indent=2, ensure_ascii=False))
        return
    print(textwrap.fill(ans.answer, 100, replace_whitespace=False) if "\n" not in ans.answer else ans.answer)
    print("\nSources:")
    for s in ans.sources:
        mark = "*" if any(c["n"] == s["n"] for c in ans.citations) else " "
        print(f" {mark}[S{s['n']}] {s['citation']} – {s['title']}  {s['url']}")
    print(
        f"\n({cfg.name}, {ans.llm['provider']}/{ans.llm['model']}, "
        f"retrieval {ans.timings_ms['retrieval']} ms, generation {ans.timings_ms['generation']} ms)"
    )


def cmd_eval(args) -> None:
    from .evaluation import load_questions, run_experiments
    from .llm import make_llm
    from .pipeline import RAGSystem

    configs = _load_grid(Path(args.grid))
    questions = load_questions()
    if args.limit:
        questions = questions[: args.limit]
    llm = make_llm(args.provider, args.model)
    judge = make_llm(args.judge_provider, args.judge_model) if args.judge else None
    system = RAGSystem(llm=llm)
    generate_for = set(args.generate or [])
    unknown = generate_for - {c.name for c in configs}
    if unknown:
        sys.exit(f"--generate names not in the grid: {sorted(unknown)}")
    report = run_experiments(system, configs, questions, generate_for=generate_for, judge=judge)
    print(f"\nWrote data/results/latest.json and latest.md ({len(report['runs'])} configs)")


def cmd_serve(args) -> None:
    import uvicorn

    uvicorn.run("aiact_rag.api:app", host=args.host, port=args.port, reload=args.reload)


def main(argv: list[str] | None = None) -> None:
    _use_utf8_output()
    load_dotenv()
    p = argparse.ArgumentParser(prog="aiact-rag", description="RAG over the EU AI Act, with evaluation.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("ingest", help="download (if needed) and parse the AI Act")
    s.add_argument("--html", help="use a local EUR-Lex HTML file instead of downloading")
    s.set_defaults(fn=cmd_ingest)

    s = sub.add_parser("ask", help="ask one question")
    s.add_argument("question")
    s.add_argument("--chunker", default="structural", choices=["structural", "fixed", "unit"])
    s.add_argument("--retriever", default="bm25", choices=["bm25", "lsa", "dense", "hybrid", "hybrid-lsa"])
    s.add_argument("--rerank", action="store_true")
    s.add_argument("-k", type=int, default=5, help="number of sources given to the LLM")
    s.add_argument("--provider", help="ollama | openai | anthropic | none (default: $LLM_PROVIDER)")
    s.add_argument("--model", help="model name (default: $LLM_MODEL)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_ask)

    s = sub.add_parser("eval", help="run an experiment grid")
    s.add_argument("--grid", default=str(Path(__file__).resolve().parents[2] / "experiments" / "offline.yaml"))
    s.add_argument(
        "--generate", nargs="*", metavar="CONFIG", help="configs to also evaluate answers for (uses the LLM)"
    )
    s.add_argument("--provider")
    s.add_argument("--model")
    s.add_argument("--judge", action="store_true", help="add an LLM-as-judge faithfulness check")
    s.add_argument("--judge-provider")
    s.add_argument("--judge-model")
    s.add_argument("--limit", type=int, help="only the first N questions (for quick tests)")
    s.set_defaults(fn=cmd_eval)

    s = sub.add_parser("serve", help="start the API")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--reload", action="store_true")
    s.set_defaults(fn=cmd_serve)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
