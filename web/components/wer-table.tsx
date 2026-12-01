import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { WerResult } from "@/lib/results";

export function WerTable({ rows }: { rows: WerResult[] }) {
  if (rows.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">No word error rate rows for this language.</p>
    );
  }
  return (
    <Table className="tabular-nums">
      <caption className="sr-only">Word error rate per STT provider and language.</caption>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead scope="col">STT</TableHead>
          <TableHead scope="col">Lang</TableHead>
          <TableHead scope="col" className="text-right">
            WER
          </TableHead>
          <TableHead scope="col" className="text-right">
            Utterances
          </TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((w) => (
          <TableRow key={`${w.stt}-${w.language}`}>
            <TableCell className="font-medium">{w.stt}</TableCell>
            <TableCell>{w.language}</TableCell>
            <TableCell className="text-right font-mono text-xs">{w.wer.toFixed(3)}</TableCell>
            <TableCell className="text-right font-mono text-xs">{w.utterances}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
