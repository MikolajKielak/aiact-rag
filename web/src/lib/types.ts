// Shapes returned by the FastAPI backend (see backend/aiact_rag/api.py).

export type Source = {
  n: number;
  id: string;
  unit_id: string;
  unit_type: "article" | "recital" | "annex";
  citation: string;
  title: string;
  body: string;
  url: string;
  score: number;
};

export type AskResponse = {
  question: string;
  answer: string;
  refused: boolean;
  citations: Source[];
  sources: Source[];
  config: { name: string; chunker: string; retriever: string; rerank: boolean };
  llm: { provider: string; model: string };
  timings_ms: { retrieval: number; generation: number };
  usage: { input_tokens?: number | null; output_tokens?: number | null };
  invalid_citations: number;
};

export type Options = {
  chunkers: string[];
  retrievers: string[];
  default_retriever: string;
  rerank_available: boolean;
};

export type MetricKey = "hit@1" | "hit@3" | "hit@5" | "hit@10" | "recall@5" | "mrr" | "ndcg@10";

export type SplitSummary = {
  n_questions: number;
  n_answerable: number;
  "hit@5_by_category": Record<string, number>;
  "hit@5_ci95": [number, number];
  mrr_ci95: [number, number];
} & Record<MetricKey, number>;

export type RunSummary = {
  dev?: SplitSummary;
  test?: SplitSummary;
  config: string;
  n_questions: number;
  n_answerable: number;
  retrieval_ms_p50: number;
  "hit@5_by_category": Record<string, number>;
  key_fact_recall?: number;
  citation_hit?: number;
  citation_precision?: number;
  correct_refusal?: number;
  faithful?: number;
  invalid_citations?: number;
  generation_ms_p50?: number | null;
} & Record<MetricKey, number>;

export type QuestionRow = {
  id: string;
  split?: "dev" | "test";
  category: string;
  question: string;
  gold_units: string[];
  top_units: string[];
  "hit@5"?: number;
  mrr?: number;
};

export type EvalReport = {
  created_at: string;
  corpus_version: string;
  n_questions: number;
  llm: { provider: string; model: string };
  runs: { summary: RunSummary; per_question: QuestionRow[] }[];
};
