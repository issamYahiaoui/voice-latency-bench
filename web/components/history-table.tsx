import { Block } from "@/components/blocks/block";
import { DataTable } from "@/components/blocks/data-table";
import { formatMs, formatSignedMs } from "@/lib/latency";
import type { ReleaseSummary } from "@/lib/history";

/** Every release's time to first audio and overhead, newest release first. */
export function HistoryTable({ releases }: { releases: ReleaseSummary[] }) {
  const rows = [...releases]
    .reverse()
    .flatMap((r) =>
      r.points.map((p) => [
        { value: r.version },
        { value: r.commit, display: <code>{r.commit}</code> },
        { value: p.harness },
        { value: p.language },
        { value: p.first_audio_p50_ms, display: formatMs(p.first_audio_p50_ms) },
        { value: p.first_audio_p95_ms, display: formatMs(p.first_audio_p95_ms) },
        p.overhead_p50_ms === null
          ? { value: "", display: "–" }
          : { value: p.overhead_p50_ms, display: formatSignedMs(p.overhead_p50_ms) },
      ]),
    );
  return (
    <Block title="results/history.json">
      <DataTable
        caption="Time to first audio per release, harness and language, in milliseconds, and the p50 overhead against the raw baseline. Column buttons sort the table."
        columns={[
          { label: "Release" },
          { label: "Commit" },
          { label: "Harness" },
          { label: "Lang" },
          { label: "p50", num: true, srSuffix: "time to first audio" },
          { label: "p95", num: true, srSuffix: "time to first audio" },
          { label: "Overhead p50", num: true },
        ]}
        rows={rows}
        rowKey={(row) => `${row[0].value}-${row[2].value}-${row[3].value}`}
        empty="No releases for this language."
      />
    </Block>
  );
}
