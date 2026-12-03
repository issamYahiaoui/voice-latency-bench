import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Not found · voice-latency-bench",
};

export default function NotFound() {
  return (
    <main id="main" className="wrap flex flex-col items-start gap-6 py-16">
      <p className="eyebrow">404</p>
      <h1 className="font-display text-4xl tracking-tight">This page does not exist.</h1>
      <p className="muted max-w-prose">
        The results and the playground are the only pages on this site.
      </p>
      <div className="flex flex-wrap gap-3">
        <Link href="/" className="btn">
          Results
        </Link>
        <Link href="/playground" className="btn outline">
          Playground
        </Link>
      </div>
    </main>
  );
}
