import Link from "next/link";
import path from "node:path";

import { ResultsView } from "@/components/results-view";
import { Section } from "@/components/section";
import { publicFileExists } from "@/lib/public-assets";
import { SAMPLE_RESULTS_PATH, loadResults, type RunMeta } from "@/lib/results";

function MetaLine({ meta }: { meta: RunMeta }) {
  const providers = Object.entries(meta.providers)
    .map(([role, name]) => `${role} ${name}`)
    .join(", ");
  const items: [string, string][] = [
    ["commit", meta.commit],
    ["machine", meta.machine],
    ["date", meta.created_at],
    ["clock", meta.clock],
    ["stt", meta.stt_mode === "streaming" ? "streaming, fed in real time" : "batch"],
    ["runs", `${meta.runs} measured, ${meta.warmup} warm-up`],
    ["python", meta.python],
    ["providers", providers || "–"],
  ];
  return (
    <dl className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
      {items.map(([label, value]) => (
        <div key={label} className="flex min-w-0 gap-1">
          <dt>{label}</dt>
          <dd className="truncate font-mono text-foreground">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function Page() {
  const { doc, source } = loadResults();
  const isSample = source === path.resolve(process.cwd(), SAMPLE_RESULTS_PATH);
  const hasVideo = publicFileExists("walkthrough.mp4");
  const hasGif = publicFileExists("demo.gif");

  return (
    <main
      id="main"
      className="mx-auto flex w-full max-w-6xl min-w-0 flex-col gap-6 px-4 py-8 sm:px-6 sm:py-12"
    >
      <header className="flex flex-col gap-3">
        <h1 className="text-4xl tracking-tight sm:text-5xl">
          Voice agent latency, <span className="fade">per harness</span>
        </h1>
        <p className="max-w-prose text-sm text-muted-foreground">
          Time to first audio for the same STT, LLM and TTS providers run through each voice agent
          harness, in English and Arabic. Overhead is measured against raw provider calls.
        </p>
        <p className="text-sm">
          <Link href="/playground" className="font-medium underline underline-offset-4">
            Try the playground
          </Link>
          <span className="text-muted-foreground">: set provider delays and watch one turn.</span>
        </p>
        <MetaLine meta={doc.meta} />
        {isSample ? (
          <p className="text-xs text-muted-foreground">
            Showing bundled sample data from a run with fake providers.
          </p>
        ) : null}
      </header>

      <ResultsView groups={doc.groups} overhead={doc.overhead} wer={doc.wer} />

      {hasVideo || hasGif ? (
        <Section id="walkthrough" title="Walkthrough">
          <div className="flex flex-col gap-4">
            {hasVideo ? (
              <video
                src="/walkthrough.mp4"
                controls
                preload="metadata"
                className="w-full rounded-[var(--radius-tile)] border border-border"
              />
            ) : null}
            {hasGif ? (
              // A plain img keeps the GIF animated and needs no image loader in a static export.
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src="/demo.gif"
                alt="Short recording of vbench running"
                className="w-full rounded-[var(--radius-tile)] border border-border"
              />
            ) : null}
          </div>
        </Section>
      ) : null}
    </main>
  );
}
