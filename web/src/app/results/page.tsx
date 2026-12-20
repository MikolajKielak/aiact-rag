import type { Metadata } from "next";
import { Suspense } from "react";

import ResultsDashboard from "@/components/ResultsDashboard";

export const metadata: Metadata = { title: "Evaluation" };

// The page shell is static; the dashboard reads fresh results from the API at
// request time and streams in behind the Suspense boundary.
export default function ResultsPage() {
  return (
    <div className="space-y-8">
      <section className="max-w-3xl space-y-3">
        <h1 className="font-serif text-3xl font-semibold tracking-tight">How well does retrieval work?</h1>
        <p className="text-lg text-text-2">
          Every pipeline variant is scored on a hand-written test set of questions whose answers were checked
          against the legal text. A question counts as a hit when the article, annex or recital that answers it is
          retrieved.
        </p>
      </section>
      <Suspense fallback={<p className="text-text-2">Loading the latest results…</p>}>
        <ResultsDashboard />
      </Suspense>
    </div>
  );
}
