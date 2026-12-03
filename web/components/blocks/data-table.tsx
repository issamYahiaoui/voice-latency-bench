"use client";

import { useState, type ReactNode } from "react";

import { compareCells } from "@/lib/table";

export interface Column {
  label: string;
  /** Right-aligned, tabular figures. */
  num?: boolean;
  /** Text read by screen readers after the label. */
  srSuffix?: string;
}

export interface Cell {
  /** What sorting compares: a number or text. */
  value: number | string;
  display?: ReactNode;
}

/** Rows of records in a block's data table, sortable by any column header. */
export function DataTable({
  caption,
  columns,
  rows,
  rowKey,
  empty,
}: {
  caption: string;
  columns: Column[];
  rows: Cell[][];
  rowKey: (row: Cell[], index: number) => string;
  empty?: string;
}) {
  const [sort, setSort] = useState<{ column: number; down: boolean } | null>(null);
  const sorted = sort
    ? [...rows].sort((a, b) => compareCells(a[sort.column].value, b[sort.column].value, sort.down))
    : rows;
  return (
    <div className="scroll">
      <table className="data">
        <caption className="sr">{caption}</caption>
        <thead>
          <tr>
            {columns.map((c, i) => (
              <th
                key={c.label}
                scope="col"
                className={c.num ? "num" : undefined}
                aria-sort={
                  sort?.column === i ? (sort.down ? "descending" : "ascending") : undefined
                }
              >
                <button
                  type="button"
                  className="sort"
                  onClick={() =>
                    setSort((s) => ({
                      column: i,
                      down: s?.column === i ? !s.down : false,
                    }))
                  }
                >
                  {c.label}
                  {c.srSuffix ? <span className="sr"> {c.srSuffix}</span> : null}
                </button>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="muted">
                {empty ?? "No rows."}
              </td>
            </tr>
          ) : (
            sorted.map((row, r) => (
              <tr key={rowKey(row, r)}>
                {row.map((cell, i) => (
                  <td key={columns[i].label} className={columns[i].num ? "num" : undefined}>
                    {cell.display ?? cell.value}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
