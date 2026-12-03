"use client";

import { useState } from "react";

import { Block } from "@/components/blocks/block";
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
  sortKey,
  label,
  srSuffix,
  onSort,
}: {
  sortKey: SortKey;
  label: string;
  srSuffix?: string;
  onSort: (key: SortKey) => void;
}) {
  return (
    <button type="button" className="sort" onClick={() => onSort(sortKey)}>
      {label}
      {srSuffix ? <span className="sr"> {srSuffix}</span> : null}
    </button>
  );
}

function ariaSort(sort: SortState, key: SortKey): "ascending" | "descending" | undefined {
  if (!sameSortKey(sort.key, key)) return undefined;
  return sort.direction === "asc" ? "ascending" : "descending";
}

export function GroupsTable({ groups }: { groups: GroupResult[] }) {
  const [sort, setSort] = useState<SortState>(INITIAL_SORT);
  const onSort = (key: SortKey) => setSort((current) => nextSort(current, key));
  const rows = sortGroups(groups, sort);
  const harnessKey: SortKey = { kind: "text", field: "harness" };
  const languageKey: SortKey = { kind: "text", field: "language" };

  return (
    <Block title="p50 and p95 per stage, ms">
      <div className="scroll">
        <table className="data">
          <caption className="sr">
            Latency per harness and language in milliseconds, p50 and p95. Column buttons sort the
            table.
          </caption>
          <thead>
            <tr>
              <th rowSpan={2} scope="col" aria-sort={ariaSort(sort, harnessKey)}>
                <SortButton sortKey={harnessKey} label="Harness" onSort={onSort} />
              </th>
              <th rowSpan={2} scope="col" aria-sort={ariaSort(sort, languageKey)}>
                <SortButton sortKey={languageKey} label="Lang" onSort={onSort} />
              </th>
              {STAT_COLUMNS.map((c) => (
                <th key={c.stage} colSpan={2} scope="colgroup" className="num group">
                  {c.label}
                </th>
              ))}
            </tr>
            <tr className="sub">
              {STAT_COLUMNS.flatMap((c) =>
                PERCENTILES.map((p) => {
                  const key: SortKey = { kind: "stat", stage: c.stage, percentile: p };
                  return (
                    <th
                      key={`${c.stage}-${p}`}
                      scope="col"
                      aria-sort={ariaSort(sort, key)}
                      className="num"
                    >
                      <SortButton sortKey={key} label={p} srSuffix={c.label} onSort={onSort} />
                    </th>
                  );
                }),
              )}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={2 + STAT_COLUMNS.length * 2} className="muted">
                  No groups for this language.
                </td>
              </tr>
            ) : (
              rows.map((g) => (
                <tr key={`${g.harness}-${g.language}`}>
                  <td>{g.harness}</td>
                  <td>{g.language}</td>
                  {STAT_COLUMNS.flatMap((c) =>
                    PERCENTILES.map((p) => (
                      <td key={`${c.stage}-${p}`} className="num">
                        {formatMs(statValue(g, c.stage, p))}
                      </td>
                    )),
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </Block>
  );
}
