"use client";

import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  STAGES,
  formatMs,
  nextSort,
  sameSortKey,
  sortGroups,
  statValue,
  type Percentile,
  type SortKey,
  type SortState,
  type StageKey,
} from "@/lib/latency";
import type { GroupResult } from "@/lib/results";

const STAT_COLUMNS: { stage: StageKey | "glue"; label: string }[] = [
  ...STAGES.map((s) => ({ stage: s.key, label: s.label })),
  { stage: "glue", label: "Glue" },
];
const PERCENTILES: Percentile[] = ["p50", "p95"];

const INITIAL_SORT: SortState = {
  key: { kind: "stat", stage: "first_audio", percentile: "p50" },
  direction: "asc",
};

function SortButton({
  sort,
  sortKey,
  label,
  onSort,
}: {
  sort: SortState;
  sortKey: SortKey;
  label: string;
  onSort: (key: SortKey) => void;
}) {
  const active = sameSortKey(sort.key, sortKey);
  const Icon = !active ? ArrowUpDown : sort.direction === "asc" ? ArrowUp : ArrowDown;
  return (
    <Button
      variant="ghost"
      size="xs"
      className={active ? "text-foreground" : "text-muted-foreground"}
      onClick={() => onSort(sortKey)}
    >
      {label}
      <Icon aria-hidden="true" />
    </Button>
  );
}

function ariaSort(sort: SortState, key: SortKey): "ascending" | "descending" | "none" {
  if (!sameSortKey(sort.key, key)) return "none";
  return sort.direction === "asc" ? "ascending" : "descending";
}

export function GroupsTable({ groups }: { groups: GroupResult[] }) {
  const [sort, setSort] = useState<SortState>(INITIAL_SORT);
  const onSort = (key: SortKey) => setSort((current) => nextSort(current, key));
  const rows = sortGroups(groups, sort);
  const harnessKey: SortKey = { kind: "text", field: "harness" };
  const languageKey: SortKey = { kind: "text", field: "language" };

  return (
    <Table className="tabular-nums">
      <caption className="sr-only">
        Latency per harness and language in milliseconds, p50 and p95. Column buttons sort the
        table.
      </caption>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead rowSpan={2} aria-sort={ariaSort(sort, harnessKey)}>
            <SortButton sort={sort} sortKey={harnessKey} label="Harness" onSort={onSort} />
          </TableHead>
          <TableHead rowSpan={2} aria-sort={ariaSort(sort, languageKey)}>
            <SortButton sort={sort} sortKey={languageKey} label="Lang" onSort={onSort} />
          </TableHead>
          {STAT_COLUMNS.map((c) => (
            <TableHead key={c.stage} colSpan={2} scope="colgroup" className="text-center">
              {c.label}
            </TableHead>
          ))}
        </TableRow>
        <TableRow className="hover:bg-transparent">
          {STAT_COLUMNS.flatMap((c) =>
            PERCENTILES.map((p) => {
              const key: SortKey = { kind: "stat", stage: c.stage, percentile: p };
              return (
                <TableHead
                  key={`${c.stage}-${p}`}
                  aria-sort={ariaSort(sort, key)}
                  className="text-right"
                >
                  <SortButton sort={sort} sortKey={key} label={p} onSort={onSort} />
                  <span className="sr-only"> {c.label}</span>
                </TableHead>
              );
            }),
          )}
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.length === 0 ? (
          <TableRow>
            <TableCell colSpan={2 + STAT_COLUMNS.length * 2} className="text-muted-foreground">
              No groups for this language.
            </TableCell>
          </TableRow>
        ) : (
          rows.map((g) => (
            <TableRow key={`${g.harness}-${g.language}`}>
              <TableCell className="font-medium">{g.harness}</TableCell>
              <TableCell>{g.language}</TableCell>
              {STAT_COLUMNS.flatMap((c) =>
                PERCENTILES.map((p) => (
                  <TableCell key={`${c.stage}-${p}`} className="text-right font-mono text-xs">
                    {formatMs(statValue(g, c.stage, p))}
                  </TableCell>
                )),
              )}
            </TableRow>
          ))
        )}
      </TableBody>
    </Table>
  );
}
