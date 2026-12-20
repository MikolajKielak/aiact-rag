"use client";

import { useId, useState } from "react";

import type { MetricKey, RunSummary } from "@/lib/types";

const METRICS: { key: MetricKey; label: string; help: string }[] = [
  { key: "mrr", label: "MRR", help: "Mean reciprocal rank: 1 if the answer is ranked first, 0.5 if second, …" },
  { key: "hit@1", label: "Hit@1", help: "Share of questions where the top result contains the answer." },
  { key: "hit@5", label: "Hit@5", help: "Share of questions where the answer is in the top 5 results." },
  { key: "ndcg@10", label: "nDCG@10", help: "Rank-aware score over the top 10 results (1 = perfect)." },
];

/** Horizontal bar chart of one metric per pipeline. One series, so one colour and no legend. */
export default function MetricChart({ summaries }: { summaries: RunSummary[] }) {
  const [metric, setMetric] = useState<MetricKey>("mrr");
  const [active, setActive] = useState<string | null>(null);
  const groupId = useId();
  const info = METRICS.find((m) => m.key === metric)!;
  const rows = [...summaries].sort((a, b) => b[metric] - a[metric]);

  return (
    <div className="space-y-4 rounded-xl border border-border bg-surface p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="radiogroup" aria-labelledby={groupId} className="flex gap-1 rounded-lg bg-surface-2 p-1">
          <span id={groupId} className="sr-only">
            Metric to plot
          </span>
          {METRICS.map((m) => (
            <button
              key={m.key}
              type="button"
              role="radio"
              aria-checked={metric === m.key}
              onClick={() => setMetric(m.key)}
              className={`rounded-md px-3 py-1.5 text-sm ${
                metric === m.key ? "bg-surface font-medium shadow-sm" : "text-text-2 hover:text-text"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
        <p className="text-sm text-text-2">{info.help}</p>
      </div>

      <ul className="space-y-2.5" aria-label={`${info.label} per pipeline, highest first`}>
        {rows.map((s) => {
          const value = s[metric];
          const isActive = active === s.config;
          return (
            <li
              key={s.config}
              className="relative grid grid-cols-[minmax(9rem,13rem)_1fr] items-center gap-3"
              onMouseEnter={() => setActive(s.config)}
              onMouseLeave={() => setActive(null)}
            >
              <span className="truncate font-mono text-xs text-text-2">{s.config}</span>
              <div
                tabIndex={0}
                aria-label={`${s.config}: ${info.label} ${value.toFixed(3)}`}
                onFocus={() => setActive(s.config)}
                onBlur={() => setActive(null)}
                className="relative flex h-7 items-center rounded-sm"
              >
                <div
                  className="h-5 rounded-r-[4px] transition-[width] duration-300"
                  style={{
                    width: `calc(${Math.max(value, 0.005)} * (100% - 3.5rem))`,
                    background: "var(--series-1)",
                    opacity: active && !isActive ? 0.45 : 1,
                  }}
                />
                <span className="ml-2 text-xs tabular-nums text-text">{value.toFixed(3)}</span>
                {isActive && (
                  <div
                    role="tooltip"
                    className="pointer-events-none absolute left-0 top-8 z-10 w-60 rounded-lg border border-border bg-surface p-3 text-xs shadow-lg"
                  >
                    <p className="mb-1 font-mono font-medium">{s.config}</p>
                    <dl className="grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
                      <dt className="text-text-2">Hit@1</dt>
                      <dd>{s["hit@1"].toFixed(3)}</dd>
                      <dt className="text-text-2">Hit@5</dt>
                      <dd>{s["hit@5"].toFixed(3)}</dd>
                      <dt className="text-text-2">MRR</dt>
                      <dd>{s.mrr.toFixed(3)}</dd>
                      <dt className="text-text-2">nDCG@10</dt>
                      <dd>{s["ndcg@10"].toFixed(3)}</dd>
                      <dt className="text-text-2">Median latency</dt>
                      <dd>{s.retrieval_ms_p50} ms</dd>
                    </dl>
                  </div>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      <div className="grid grid-cols-[minmax(9rem,13rem)_1fr] gap-3 text-xs text-text-2" aria-hidden="true">
        <span />
        <div className="mr-14 flex justify-between border-t border-border pt-1">
          <span>0</span>
          <span>0.5</span>
          <span>1.0</span>
        </div>
      </div>
    </div>
  );
}
