import { Block } from "@/components/blocks/block";
import { DataTable } from "@/components/blocks/data-table";
import type { WerResult } from "@/lib/results";

export function WerTable({ rows }: { rows: WerResult[] }) {
  return (
    <Block title="wer per stt and language">
      <DataTable
        caption="Word error rate per STT provider and language. Column buttons sort the table."
        columns={[
          { label: "STT" },
          { label: "Lang" },
          { label: "WER", num: true },
          { label: "Utterances", num: true },
        ]}
        rows={rows.map((w) => [
          { value: w.stt },
          { value: w.language },
          { value: w.wer, display: w.wer.toFixed(3) },
          { value: w.utterances },
        ])}
        rowKey={(row) => `${row[0].value}-${row[1].value}`}
        empty="No word error rate rows for this language."
      />
    </Block>
  );
}
