import type { Source } from "@/lib/types";

const CITATION = /\[S\d+(?:\s*[,;]\s*S?\d+)*\]/g;

/** Render answer text with [S1]-style markers turned into links to the source cards. */
export default function Answer({ text, sources }: { text: string; sources: Source[] }) {
  const byNumber = new Map(sources.map((s) => [s.n, s]));
  const paragraphs = text.split(/\n{2,}/);

  return (
    <div className="space-y-3 font-serif text-[1.075rem] leading-relaxed">
      {paragraphs.map((para, i) => {
        const parts: React.ReactNode[] = [];
        let last = 0;
        for (const match of para.matchAll(CITATION)) {
          parts.push(para.slice(last, match.index));
          const numbers = [...match[0].matchAll(/\d+/g)].map((m) => Number(m[0]));
          numbers.forEach((n) => {
            const src = byNumber.get(n);
            parts.push(
              src ? (
                <a
                  key={`${match.index}-${n}`}
                  href={`#source-${n}`}
                  aria-label={`Source ${n}: ${src.citation}`}
                  className="mx-0.5 inline-block rounded bg-accent-soft px-1.5 align-baseline font-sans text-xs font-semibold text-accent no-underline hover:underline"
                >
                  {src.citation}
                </a>
              ) : (
                <span
                  key={`${match.index}-${n}`}
                  className="mx-0.5 rounded bg-danger-soft px-1.5 font-sans text-xs text-danger"
                  title="The model cited a source that does not exist"
                >
                  S{n}?
                </span>
              ),
            );
          });
          last = (match.index ?? 0) + match[0].length;
        }
        parts.push(para.slice(last));
        return (
          <p key={i} className="whitespace-pre-line">
            {parts}
          </p>
        );
      })}
    </div>
  );
}
