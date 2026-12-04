import { Block } from "@/components/blocks/block";
import { DataTable } from "@/components/blocks/data-table";
import { formatMs } from "@/lib/latency";
import type { GroupResult } from "@/lib/results";

/** Time to stop the reply's audio after the user talks over it, per harness and language. */
export function StopTable({ groups }: { groups: GroupResult[] }) {
  return (
    <Block title="time to stop audio after a barge-in, ms">
      <DataTable
        caption="Milliseconds from the user talking over the reply to its audio stopping, p50 and p95. Column buttons sort the table."
        columns={[
          { label: "Harness" },
          { label: "Lang" },
          { label: "p50", num: true },
          { label: "p95", num: true },
        ]}
        rows={groups.map((g) => [
          { value: g.harness },
          { value: g.language },
          { value: g.stop.p50_ms, display: formatMs(g.stop.p50_ms) },
          { value: g.stop.p95_ms, display: formatMs(g.stop.p95_ms) },
        ])}
        rowKey={(row) => `${row[0].value}-${row[1].value}`}
        empty="No groups for this language."
      />
    </Block>
  );
}
