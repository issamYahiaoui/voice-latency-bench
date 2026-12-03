import type { Metadata } from "next";
import Link from "next/link";

import { Playground } from "@/components/playground";
import { recordedRun } from "@/lib/playground";
import { loadResults } from "@/lib/results";

export const metadata: Metadata = {
  title: "voice-latency-bench playground",
  description:
    "Set STT, LLM and TTS delays and watch one voice turn per harness. Runs the vbench raw pipeline in your browser with Pyodide.",
};

export default function PlaygroundPage() {
  const { doc } = loadResults();
  const recorded = recordedRun(doc);

  return (
    <main className="mx-auto flex w-full max-w-4xl min-w-0 flex-col gap-6 px-4 py-8 sm:px-6 sm:py-12">
      <header className="flex flex-col gap-3">
        <nav className="text-sm">
          <Link href="/" className="text-muted-foreground underline-offset-4 hover:underline">
            ← Results
          </Link>
        </nav>
        <h1 className="text-2xl font-semibold tracking-tight">
          <span className="text-amber">voice-latency-bench</span> playground
        </h1>
        <p className="max-w-prose text-sm text-muted-foreground">
          How long from the moment the user stops speaking until the agent&apos;s first audio? Set
          how slow each provider is and see one turn through each harness. The vbench raw pipeline
          runs in this tab, in Python on WebAssembly.
        </p>
        <p className="max-w-prose rounded-md border border-border px-3 py-2 text-xs text-muted-foreground">
          All providers here are fakes with the delays you set; no real STT, LLM or TTS is called.
          Pipecat and LiveKit Agents cannot run in a browser, so their own time comes from a
          recorded benchmark run on a CI machine and is assumed not to depend on the delays. What
          you type stays in this page: nothing is sent, stored or logged.
        </p>
      </header>
      <Playground recorded={recorded} />
    </main>
  );
}
