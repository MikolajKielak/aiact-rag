import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "AI Act RAG", template: "%s · AI Act RAG" },
  description:
    "Ask questions about the EU AI Act and get answers that cite the exact article, with a public evaluation of how well retrieval works.",
};

const nav = [
  { href: "/", label: "Ask" },
  { href: "/results", label: "Evaluation" },
  { href: "/about", label: "How it works" },
];

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="flex min-h-full flex-col">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-accent focus:px-4 focus:py-2 focus:text-accent-ink"
        >
          Skip to content
        </a>
        <header className="border-b border-border bg-surface">
          <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-5 py-4">
            <Link href="/" className="flex items-baseline gap-2 no-underline">
              <span className="font-serif text-xl font-semibold tracking-tight">AI Act RAG</span>
              <span className="text-sm text-text-2">Regulation (EU) 2024/1689</span>
            </Link>
            <nav aria-label="Main">
              <ul className="flex gap-1 text-sm">
                {nav.map((item) => (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      className="rounded-md px-3 py-2 text-text-2 hover:bg-surface-2 hover:text-text"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-5 py-10">
          {children}
        </main>
        <footer className="border-t border-border text-sm text-text-2">
          <div className="mx-auto flex max-w-5xl flex-col gap-1 px-5 py-6 sm:flex-row sm:justify-between">
            <p>Not legal advice. Answers can be wrong: always check the linked text on EUR-Lex.</p>
            <p>
              Source text: <a className="underline" href="https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng">EUR-Lex</a>,
              © European Union
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
