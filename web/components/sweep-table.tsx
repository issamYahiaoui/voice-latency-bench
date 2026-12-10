import { Block } from "@/components/blocks/block";
import { DataTable } from "@/components/blocks/data-table";
import { formatMs, formatSignedMs, type SweepRow } from "@/lib/latency";

const overheadCell = (value: number | undefined) =>
  value === undefined
    ? { value: "", display: "baseline" }
    : { value, display: formatSignedMs(value) };

/** Time to first audio and harness overhead at each number of concurrent sessions. */
export function SweepTable({ rows }: { rows: SweepRow[] }) {
  return (
    <Block title="time to first audio by concurrent sessions, ms">
      <DataTable
        caption="Time to first audio, p50 and p95, with that many sessions of the harness running at once, and overhead against the raw baseline at the same level. Column buttons sort the table."
        columns={[
          { label: "Harness" },
          { label: "Lang" },
          { label: "Sessions", num: true },
          { label: "Turns", num: true },
          { label: "p50", num: true },
          { label: "p95", num: true },
          { label: "Overhead p50", num: true },
          { label: "Overhead p95", num: true },
        ]}
        rows={rows.map((r) => [
          { value: r.harness },
          { value: r.language },
          { value: r.concurrency },
          { value: r.turns },
          { value: r.p50_ms, display: formatMs(r.p50_ms) },
          { value: r.p95_ms, display: formatMs(r.p95_ms) },
          overheadCell(r.overhead?.p50_ms),
          overheadCell(r.overhead?.p95_ms),
        ])}
        rowKey={(row) => `${row[0].value}-${row[1].value}-${row[2].value}`}
        empty="No groups for this language."
      />
    </Block>
  );
}
