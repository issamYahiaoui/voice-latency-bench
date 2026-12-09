import { Block } from "@/components/blocks/block";
import { DataTable } from "@/components/blocks/data-table";
import { formatMs } from "@/lib/latency";
import type { GroupResult } from "@/lib/results";

const formatMb = (mb: number) => mb.toFixed(1);

/** CPU time per turn and the process memory high-water mark, per harness and language. */
export function ResourceTable({ groups }: { groups: GroupResult[] }) {
  const measured = groups.flatMap((g) => (g.resources ? [{ ...g, resources: g.resources }] : []));
  return (
    <Block title="CPU ms per turn, peak memory MiB">
      <DataTable
        caption="CPU time of the process during each measured turn, p50 and p95, then the memory high-water mark after the group and how far its turns raised it. Column buttons sort the table."
        columns={[
          { label: "Harness" },
          { label: "Lang" },
          { label: "CPU p50", num: true },
          { label: "CPU p95", num: true },
          { label: "Peak RSS", num: true },
          { label: "Growth", num: true },
        ]}
        rows={measured.map(({ harness, language, resources: r }) => [
          { value: harness },
          { value: language },
          { value: r.cpu_ms.p50_ms, display: formatMs(r.cpu_ms.p50_ms) },
          { value: r.cpu_ms.p95_ms, display: formatMs(r.cpu_ms.p95_ms) },
          { value: r.peak_rss_mb, display: formatMb(r.peak_rss_mb) },
          { value: r.peak_rss_growth_mb, display: formatMb(r.peak_rss_growth_mb) },
        ])}
        rowKey={(row) => `${row[0].value}-${row[1].value}`}
        empty="No groups for this language."
      />
    </Block>
  );
}
