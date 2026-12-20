import type { Source } from "@/lib/types";

const TYPE_LABEL = { article: "Article", recital: "Recital", annex: "Annex" } as const;

export default function SourceCard({ source, cited }: { source: Source; cited: boolean }) {
  const words = source.body.split(/\s+/);
  const preview = words.slice(0, 45).join(" ") + (words.length > 45 ? " …" : "");

  return (
    <li
      id={`source-${source.n}`}
      tabIndex={-1}
      className={`scroll-mt-6 rounded-lg border bg-surface p-4 target:ring-2 target:ring-accent ${
        cited ? "border-accent/50" : "border-border"
      }`}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-medium">
          <span className="mr-2 font-mono text-xs text-text-2">S{source.n}</span>
          {source.citation}
          {source.title && <span className="text-text-2"> – {source.title}</span>}
        </h3>
        <div className="flex items-center gap-2 text-xs">
          {cited && (
            <span className="rounded-full bg-accent-soft px-2 py-0.5 font-medium text-accent">Cited</span>
          )}
          <span className="rounded-full bg-surface-2 px-2 py-0.5 text-text-2">{TYPE_LABEL[source.unit_type]}</span>
        </div>
      </div>
      <p className="mt-2 text-sm leading-relaxed text-text-2">{preview}</p>
      <div className="mt-3 flex flex-wrap items-center gap-4 text-sm">
        {words.length > 45 && (
          <details className="w-full">
            <summary className="cursor-pointer text-accent">Show full passage</summary>
            <p className="mt-2 whitespace-pre-line text-sm leading-relaxed">{source.body}</p>
          </details>
        )}
        <a href={source.url} target="_blank" rel="noreferrer" className="text-accent underline">
          Open on EUR-Lex<span className="sr-only"> (opens in a new tab)</span>
        </a>
        <span className="text-xs text-text-2">relevance score {source.score}</span>
      </div>
    </li>
  );
}
