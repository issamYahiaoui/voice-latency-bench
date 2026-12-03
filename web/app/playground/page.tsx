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
    <main id="main" className="wrap page">
      <header className="page-head">
        <h1>
          One voice turn, <span className="fade">in the playground</span>
        </h1>
        <p className="lead">
          How long from the moment the user stops speaking until the agent&apos;s first audio? Set
          how slow each provider is and see one turn through each harness. The vbench raw pipeline
          runs in this tab, in Python on WebAssembly.
        </p>
        <p className="note">
          All providers here are fakes with the delays you set; no real STT, LLM or TTS is called.
          Pipecat and LiveKit Agents cannot run in a browser, so their own time comes from a
          recorded benchmark run on a CI machine and is assumed not to depend on the delays. What
          you type stays in this page: nothing is sent, stored or logged.
        </p>
        <div className="page-acts">
          <Link href="/" className="btn outline">
            Results
          </Link>
        </div>
      </header>
      <Playground recorded={recorded} />
    </main>
  );
}
