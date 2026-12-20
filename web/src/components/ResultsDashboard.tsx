import { getLatestEval } from "@/lib/api";
import type { EvalReport, RunSummary } from "@/lib/types";

import MetricChart from "./MetricChart";

const pct = (v: number | undefined) => (v === undefined || Number.isNaN(v) ? "–" : `${(v * 100).toFixed(1)}%`);
const num = (v: number | undefined) => (v === undefined || Number.isNaN(v) ? "–" : v.toFixed(3));

export default async function ResultsDashboard() {
  const result = await getLatestEval();
  if (!result.ok) {
    return (
      <p role="status" className="rounded-lg bg-surface-2 px-4 py-3 text-text-2">
        {result.reason === "empty" ? (
          <>
            No results yet. Run <code className="font-mono">aiact-rag eval</code> in the backend folder.
          </>
        ) : (
          <>
            Cannot reach the API. Start it with <code className="font-mono">aiact-rag serve</code>.
          </>
        )}
      </p>
    );
  }
  return <Dashboard report={result.data} />;
}

function Dashboard({ report }: { report: EvalReport }) {
  // Pick the best pipeline on the dev questions, but show scores on the held-out test questions.
  const devMrr = (s: RunSummary) => (s.dev ?? s).mrr;
  const runs = report.runs.map((r) => ({ ...r, summary: { ...r.summary, ...r.summary.test } }));
  const summaries = runs.map((r) => r.summary);
  const best = [...runs].sort((a, b) => devMrr(b.summary) - devMrr(a.summary))[0];
  const misses = best.per_question.filter((q) => q["hit@5"] === 0 && q.split !== "test");
  const ci = best.summary.test?.["hit@5_ci95"];
  const generated = summaries.filter((s) => s.key_fact_recall !== undefined);

  return (
    <div className="space-y-10">
      <dl className="grid gap-3 sm:grid-cols-4">
        <Stat label="Best pipeline (on dev questions)" value={best.summary.config} mono />
        <Stat
          label="Hit@5 of best (test)"
          value={pct(best.summary["hit@5"]) + (ci ? ` (95% CI ${pct(ci[0])}–${pct(ci[1])})` : "")}
        />
        <Stat
          label="Questions"
          value={`${report.n_questions} (scores use ${best.summary.n_answerable} answerable test questions)`}
        />
        <Stat label="Last run" value={new Date(report.created_at).toLocaleDateString("en-GB", { dateStyle: "medium" })} />
      </dl>

      <section className="space-y-3">
        <h2 className="font-serif text-xl font-semibold">Pipelines compared</h2>
        <MetricChart summaries={summaries} />
      </section>

      <section className="space-y-3">
        <h2 className="font-serif text-xl font-semibold">All retrieval metrics</h2>
        <div className="overflow-x-auto rounded-lg border border-border bg-surface">
          <table className="w-full text-sm">
            <caption className="sr-only">Retrieval metrics per pipeline, sorted by MRR</caption>
            <thead className="bg-surface-2 text-left text-text-2">
              <tr>
                {["Pipeline", "Hit@1", "Hit@5", "Recall@5", "MRR", "nDCG@10", "Median ms"].map((h) => (
                  <th key={h} scope="col" className="px-3 py-2 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[...summaries]
                .sort((a, b) => b.mrr - a.mrr)
                .map((s) => (
                  <tr key={s.config} className="border-t border-border">
                    <th scope="row" className="px-3 py-2 text-left font-mono font-normal">
                      {s.config}
                    </th>
                    <td className="px-3 py-2 tabular-nums">{pct(s["hit@1"])}</td>
                    <td className="px-3 py-2 tabular-nums">{pct(s["hit@5"])}</td>
                    <td className="px-3 py-2 tabular-nums">{pct(s["recall@5"])}</td>
                    <td className="px-3 py-2 tabular-nums">{num(s.mrr)}</td>
                    <td className="px-3 py-2 tabular-nums">{num(s["ndcg@10"])}</td>
                    <td className="px-3 py-2 tabular-nums">{s.retrieval_ms_p50}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </section>

      {generated.length > 0 && <AnswerTable summaries={generated} />}

      <section className="grid gap-8 lg:grid-cols-2">
        <div className="space-y-3">
          <h2 className="font-serif text-xl font-semibold">Hit@5 by question type</h2>
          <p className="text-sm text-text-2">
            For <span className="font-mono">{best.summary.config}</span>.
          </p>
          <table className="w-full rounded-lg border border-border bg-surface text-sm">
            <caption className="sr-only">Hit at 5 per question category for the best pipeline</caption>
            <thead className="bg-surface-2 text-left text-text-2">
              <tr>
                <th scope="col" className="px-3 py-2 font-medium">Category</th>
                <th scope="col" className="px-3 py-2 font-medium">Hit@5</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(best.summary["hit@5_by_category"]).map(([cat, v]) => (
                <tr key={cat} className="border-t border-border">
                  <th scope="row" className="px-3 py-2 text-left font-normal">{cat}</th>
                  <td className="px-3 py-2 tabular-nums">{pct(v)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="space-y-3">
          <h2 className="font-serif text-xl font-semibold">Where the best pipeline fails</h2>
          <p className="text-sm text-text-2">Dev questions whose answer was not in the top 5 results. Test failures are not shown, so they
            can&apos;t influence tuning.</p>
          <ul className="space-y-2 text-sm">
            {misses.map((q) => (
              <li key={q.id} className="rounded-lg border border-border bg-surface p-3">
                <p>{q.question}</p>
                <p className="mt-1 text-xs text-text-2">
                  Expected <span className="font-mono">{q.gold_units.join(", ")}</span> · got{" "}
                  <span className="font-mono">{q.top_units.slice(0, 3).join(", ")}</span>
                </p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <p className="text-sm text-text-2">
        Corpus: {report.corpus_version}. Metrics are computed per provision, so pipelines with different chunk
        sizes are compared fairly.
      </p>
    </div>
  );
}

function Stat({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <dt className="text-xs uppercase tracking-wide text-text-2">{label}</dt>
      <dd className={`mt-1 text-lg font-semibold ${mono ? "font-mono text-base" : ""}`}>{value}</dd>
    </div>
  );
}

function AnswerTable({ summaries }: { summaries: RunSummary[] }) {
  return (
    <section className="space-y-3">
      <h2 className="font-serif text-xl font-semibold">Answer quality</h2>
      <div className="overflow-x-auto rounded-lg border border-border bg-surface">
        <table className="w-full text-sm">
          <caption className="sr-only">Answer metrics for pipelines evaluated with a language model</caption>
          <thead className="bg-surface-2 text-left text-text-2">
            <tr>
              {["Pipeline", "Key facts", "Cites gold", "Citation precision", "Correct refusal", "Faithful", "Median gen ms"].map(
                (h) => (
                  <th key={h} scope="col" className="px-3 py-2 font-medium">
                    {h}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {summaries.map((s) => (
              <tr key={s.config} className="border-t border-border">
                <th scope="row" className="px-3 py-2 text-left font-mono font-normal">{s.config}</th>
                <td className="px-3 py-2 tabular-nums">{pct(s.key_fact_recall)}</td>
                <td className="px-3 py-2 tabular-nums">{pct(s.citation_hit)}</td>
                <td className="px-3 py-2 tabular-nums">{pct(s.citation_precision)}</td>
                <td className="px-3 py-2 tabular-nums">{pct(s.correct_refusal)}</td>
                <td className="px-3 py-2 tabular-nums">{pct(s.faithful)}</td>
                <td className="px-3 py-2 tabular-nums">{s.generation_ms_p50 ?? "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
