"use client";

import { useEffect, useId, useRef, useState } from "react";

import type { AskResponse, Options } from "@/lib/types";

import Answer from "./Answer";
import SourceCard from "./SourceCard";

const EXAMPLES = [
  "What are the maximum fines for using a prohibited AI practice?",
  "Can employers use AI to recognise the emotions of their employees?",
  "Is CV screening software used in recruitment high-risk?",
  "Do chatbots have to tell users that they are talking to an AI?",
];

const RETRIEVER_LABELS: Record<string, string> = {
  bm25: "BM25 (keywords)",
  lsa: "LSA (TF-IDF + SVD)",
  "hybrid-lsa": "Hybrid: BM25 + LSA",
  dense: "Dense embeddings",
  hybrid: "Hybrid: BM25 + embeddings",
};

type Status = { kind: "idle" } | { kind: "loading" } | { kind: "error"; message: string } | { kind: "done"; data: AskResponse };

export default function AskPanel() {
  const [question, setQuestion] = useState("");
  const [options, setOptions] = useState<Options | null>(null);
  const [chunker, setChunker] = useState("structural");
  const [retriever, setRetriever] = useState("");
  const [rerank, setRerank] = useState(false);
  const [k, setK] = useState(5);
  const [status, setStatus] = useState<Status>({ kind: "idle" });
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const ids = { q: useId(), chunker: useId(), retriever: useId(), k: useId(), hint: useId() };

  useEffect(() => {
    fetch("/api/options")
      .then((r) => (r.ok ? r.json() : Promise.reject(r)))
      .then((o: Options) => {
        setOptions(o);
        setRetriever(o.default_retriever);
      })
      .catch(() => setOptions(null));
  }, []);

  async function ask(q: string) {
    const trimmed = q.trim();
    if (trimmed.length < 3) {
      setStatus({ kind: "error", message: "Please type a question of at least a few words." });
      inputRef.current?.focus();
      return;
    }
    setStatus({ kind: "loading" });
    try {
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: trimmed, chunker, retriever: retriever || undefined, rerank, k }),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => null);
        const message =
          res.status >= 500 && !detail
            ? "Cannot reach the API. Start it with: aiact-rag serve"
            : (detail?.detail ?? `Request failed (${res.status}).`);
        setStatus({ kind: "error", message: typeof message === "string" ? message : "Invalid request." });
        return;
      }
      setStatus({ kind: "done", data: (await res.json()) as AskResponse });
    } catch {
      setStatus({ kind: "error", message: "Cannot reach the API. Start it with: aiact-rag serve" });
    }
  }

  const busy = status.kind === "loading";

  return (
    <div className="space-y-8">
      <form
        className="space-y-4 rounded-xl border border-border bg-surface p-5 shadow-sm"
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
      >
        <label htmlFor={ids.q} className="block font-medium">
          Your question
        </label>
        <textarea
          id={ids.q}
          ref={inputRef}
          rows={2}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              ask(question);
            }
          }}
          aria-describedby={ids.hint}
          placeholder="e.g. Which AI practices are prohibited?"
          className="w-full resize-y rounded-lg border border-border bg-bg px-3 py-2 text-base placeholder:text-text-2 focus:border-accent"
        />
        <p id={ids.hint} className="text-sm text-text-2">
          Press Enter to ask, Shift+Enter for a new line.
        </p>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg bg-accent px-5 py-2.5 font-medium text-accent-ink disabled:opacity-60"
          >
            {busy ? "Searching…" : "Ask"}
          </button>
          <span className="text-sm text-text-2">or try:</span>
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              type="button"
              onClick={() => {
                setQuestion(ex);
                ask(ex);
              }}
              className="rounded-full border border-border px-3 py-1 text-sm text-text-2 hover:border-accent hover:text-text"
            >
              {ex}
            </button>
          ))}
        </div>

        <details className="rounded-lg bg-surface-2 p-3 text-sm">
          <summary className="cursor-pointer font-medium">Retrieval settings</summary>
          <div className="mt-3 grid gap-4 sm:grid-cols-4">
            <div className="space-y-1">
              <label htmlFor={ids.chunker} className="block text-text-2">
                Chunking
              </label>
              <select
                id={ids.chunker}
                value={chunker}
                onChange={(e) => setChunker(e.target.value)}
                className="w-full rounded-md border border-border bg-surface px-2 py-1.5"
              >
                <option value="structural">Structural (by paragraph)</option>
                <option value="fixed">Fixed 200-word windows</option>
                <option value="unit">Whole provisions</option>
              </select>
            </div>
            <div className="space-y-1">
              <label htmlFor={ids.retriever} className="block text-text-2">
                Retriever
              </label>
              <select
                id={ids.retriever}
                value={retriever}
                onChange={(e) => setRetriever(e.target.value)}
                disabled={!options}
                className="w-full rounded-md border border-border bg-surface px-2 py-1.5"
              >
                {(options?.retrievers ?? []).map((r) => (
                  <option key={r} value={r}>
                    {RETRIEVER_LABELS[r] ?? r}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1">
              <label htmlFor={ids.k} className="block text-text-2">
                Passages to use
              </label>
              <input
                id={ids.k}
                type="number"
                min={1}
                max={10}
                value={k}
                onChange={(e) => setK(Math.min(10, Math.max(1, Number(e.target.value) || 1)))}
                className="w-full rounded-md border border-border bg-surface px-2 py-1.5"
              />
            </div>
            <label className="flex items-center gap-2 self-end pb-1.5">
              <input
                type="checkbox"
                checked={rerank}
                disabled={!options?.rerank_available}
                onChange={(e) => setRerank(e.target.checked)}
              />
              <span className={options?.rerank_available ? "" : "text-text-2"}>
                Cross-encoder rerank{options && !options.rerank_available && " (install the dense extra)"}
              </span>
            </label>
          </div>
        </details>
      </form>

      <section aria-live="polite" aria-busy={busy} className="space-y-6">
        {status.kind === "loading" && <p className="text-text-2">Retrieving passages and writing an answer…</p>}
        {status.kind === "error" && (
          <p role="alert" className="rounded-lg bg-danger-soft px-4 py-3 text-danger">
            {status.message}
          </p>
        )}
        {status.kind === "done" && <Result data={status.data} />}
      </section>
    </div>
  );
}

function Result({ data }: { data: AskResponse }) {
  const cited = new Set(data.citations.map((c) => c.n));
  const extractive = data.llm.provider === "none";

  return (
    <>
      <article className="space-y-4 rounded-xl border border-border bg-surface p-6">
        <h2 className="text-sm font-medium uppercase tracking-wide text-text-2">
          {extractive ? "Most relevant passages" : "Answer"}
        </h2>
        {extractive && (
          <p className="rounded-lg bg-surface-2 px-3 py-2 text-sm text-text-2">
            No language model is configured, so this shows the best passages instead of a written answer. Set{" "}
            <code className="font-mono">LLM_PROVIDER=ollama</code> in <code className="font-mono">.env</code> to
            get answers.
          </p>
        )}
        {data.refused ? (
          <p className="font-serif text-lg">
            The retrieved passages don&apos;t answer this question, so no answer was written.
          </p>
        ) : (
          <Answer text={data.answer} sources={data.sources} />
        )}
        <dl className="flex flex-wrap gap-x-6 gap-y-1 border-t border-border pt-3 text-xs text-text-2">
          <div className="flex gap-1">
            <dt>Pipeline:</dt>
            <dd className="font-mono">{data.config.name}</dd>
          </div>
          <div className="flex gap-1">
            <dt>Model:</dt>
            <dd className="font-mono">
              {data.llm.provider}/{data.llm.model}
            </dd>
          </div>
          <div className="flex gap-1">
            <dt>Retrieval:</dt>
            <dd>{data.timings_ms.retrieval} ms</dd>
          </div>
          {!extractive && (
            <div className="flex gap-1">
              <dt>Generation:</dt>
              <dd>{data.timings_ms.generation} ms</dd>
            </div>
          )}
          {data.invalid_citations > 0 && (
            <div className="flex gap-1 text-danger">
              <dt>Invalid citations:</dt>
              <dd>{data.invalid_citations}</dd>
            </div>
          )}
        </dl>
      </article>

      <section className="space-y-3">
        <h2 className="font-serif text-xl font-semibold">Sources given to the model</h2>
        <ol className="space-y-3">
          {data.sources.map((s) => (
            <SourceCard key={s.id} source={s} cited={cited.has(s.n)} />
          ))}
        </ol>
      </section>
    </>
  );
}
