import AskPanel from "@/components/AskPanel";

// Server Component: the heading and intro are prerendered as static HTML.
// Only <AskPanel> is a Client Component, because it needs state and events.
export default function Home() {
  return (
    <div className="space-y-8">
      <section className="max-w-3xl space-y-3">
        <h1 className="font-serif text-3xl font-semibold tracking-tight sm:text-4xl">
          Ask the EU AI Act
        </h1>
        <p className="text-lg text-text-2">
          Answers are written only from retrieved passages of the regulation, and every claim
          cites the article, annex or recital it comes from, with a link to the official text.
        </p>
      </section>
      <AskPanel />
    </div>
  );
}
