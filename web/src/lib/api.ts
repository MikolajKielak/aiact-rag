import "server-only";

import type { EvalReport } from "./types";

const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

export type Loaded<T> = { ok: true; data: T } | { ok: false; reason: "offline" | "empty" };

/** Server-side fetch of the latest evaluation report from the FastAPI backend. */
export async function getLatestEval(): Promise<Loaded<EvalReport>> {
  try {
    const res = await fetch(`${API_URL}/api/eval/latest`);
    if (res.status === 404) return { ok: false, reason: "empty" };
    if (!res.ok) return { ok: false, reason: "offline" };
    return { ok: true, data: (await res.json()) as EvalReport };
  } catch {
    return { ok: false, reason: "offline" };
  }
}
