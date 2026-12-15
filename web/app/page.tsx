import Link from "next/link";
import path from "node:path";

import { CodeBlock } from "@/components/blocks/code-block";
import { JsonBlock } from "@/components/blocks/json-tree";
import { ResultsView } from "@/components/results-view";
import { Section } from "@/components/section";
import { loadHistory } from "@/lib/history";
import { publicFileExists } from "@/lib/public-assets";
import { SAMPLE_RESULTS_PATH, loadResults } from "@/lib/results";

const REPRODUCE = `git clone https://github.com/issamYahiaoui/voice-latency-bench
cd voice-latency-bench && uv sync --all-extras
make bench    # fixed-delay fakes, writes results/latest.json`;

export default function Page() {
  const { doc, source } = loadResults();
  const isSample = source === path.resolve(process.cwd(), SAMPLE_RESULTS_PATH);
  const hasVideo = publicFileExists("walkthrough.mp4");
  const hasGif = publicFileExists("demo.gif");
  const { releases } = loadHistory();
  const { meta } = doc;

  return (
    <main id="main" className="wrap page">
      <header className="page-head">
        <h1>
          Voice agent latency, <span className="fade">per harness</span>
        </h1>
        <p className="lead">
          Time to first audio for the same STT, LLM and TTS providers run through each voice agent
          harness, in English, Arabic, French and Spanish, and the time each takes to go quiet when the user talks
          over it. Overhead is measured against raw provider calls.
        </p>
        <div className="page-acts">
          <Link href="/playground" className="btn arrow">
            Try the playground
          </Link>
          <p className="meta">
            Commit <code>{meta.commit}</code>, {meta.runs} runs per group, {meta.created_at}.
            {isSample ? " Bundled sample data from a run with fake providers." : null}
          </p>
        </div>
      </header>

      <ResultsView
        groups={doc.groups}
        overhead={doc.overhead}
        wer={doc.wer}
        bargeInAfterMs={meta.barge_in_after_ms}
        releases={releases}
      />

      <Section
        id="run"
        title="This run"
        description="Where these numbers come from, and the commands that produce them again."
      >
        <div className="pair">
          <JsonBlock title="results/latest.json · meta" value={meta} />
          <CodeBlock title="reproduce.sh" lang="sh" source={REPRODUCE} />
        </div>
      </Section>

      {hasVideo || hasGif ? (
        <Section id="walkthrough" title="Walkthrough">
          <div className="stack">
            {hasVideo ? (
              <video src="/walkthrough.mp4" controls preload="metadata" className="media" />
            ) : null}
            {hasGif ? (
              // A plain img keeps the GIF animated and needs no image loader in a static export.
              // eslint-disable-next-line @next/next/no-img-element
              <img src="/demo.gif" alt="Short recording of vbench running" className="media" />
            ) : null}
          </div>
        </Section>
      ) : null}
    </main>
  );
}
