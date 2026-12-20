# Web frontend

Next.js (App Router) + TypeScript + Tailwind CSS. See the root `README.md` for the full project.

```bash
npm install
npm run dev     # http://localhost:3000 (expects the API on http://127.0.0.1:8000)
```

- `src/app/page.tsx` – Ask page (static shell + `AskPanel` client component)
- `src/app/results/page.tsx` – evaluation dashboard (server component, streamed with Suspense)
- `src/app/about/page.tsx` – static explainer
- `next.config.ts` – proxies `/api/*` to the FastAPI backend (`API_URL`)

This Next.js version differs from older ones; read `AGENTS.md` and `node_modules/next/dist/docs/` before changing framework-level code.
