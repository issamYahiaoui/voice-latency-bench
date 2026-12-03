import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Not found · voice-latency-bench",
};

export default function NotFound() {
  return (
    <main id="main" className="wrap page">
      <header className="page-head">
        <p className="eyebrow">404</p>
        <h1>This page does not exist.</h1>
        <p className="lead">The results and the playground are the only pages on this site.</p>
        <div className="page-acts">
          <Link href="/" className="btn">
            Results
          </Link>
          <Link href="/playground" className="btn outline">
            Playground
          </Link>
        </div>
      </header>
    </main>
  );
}
