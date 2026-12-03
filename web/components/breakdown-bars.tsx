import { SEGMENTS, breakdownSegments, formatMs, percentOf, segmentsTotal } from "@/lib/latency";
import type { GroupResult } from "@/lib/results";

import { Block } from "./blocks/block";
import { SEGMENT_FILL } from "./segments";

export function BreakdownBars({ groups, scaleMs }: { groups: GroupResult[]; scaleMs: number }) {
  if (groups.length === 0) {
    return <p className="muted">No groups for this language.</p>;
  }
  return (
    <Block title="p50 time to first audio by segment, ms">
      <div className="chart">
        <ul
          className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground"
          aria-label="Legend"
        >
          {SEGMENTS.map((s) => (
            <li key={s.key} className="flex items-center gap-2">
              <span
                aria-hidden="true"
                className={`inline-block h-3 w-6 rounded-full border border-line-strong ${SEGMENT_FILL[s.key]}`}
              />
              {s.label}
            </li>
          ))}
        </ul>
        <ul className="flex flex-col gap-6">
          {groups.map((g) => {
            const segments = breakdownSegments(g);
            const name = `${g.harness}, ${g.language}`;
            if (!segments) {
              return (
                <li key={name} className="text-sm text-muted-foreground">
                  {name}: stage data incomplete.
                </li>
              );
            }
            const total = segmentsTotal(segments);
            const label =
              `${name}: ` +
              segments.map((s) => `${s.label} ${formatMs(s.ms)} ms`).join(", ") +
              `; first audio ${formatMs(total)} ms at p50.`;
            return (
              <li key={name} className="flex flex-col gap-2">
                <div className="flex items-baseline justify-between gap-2 text-sm">
                  <span className="font-medium">{name}</span>
                  <span className="font-mono text-xs tabular-nums">{formatMs(total)} ms</span>
                </div>
                <div
                  role="img"
                  aria-label={label}
                  className="flex h-4 w-full overflow-hidden rounded-full border border-border bg-background"
                >
                  <div className="flex h-full" style={{ width: `${percentOf(total, scaleMs)}%` }}>
                    {segments.map((s) => (
                      <div
                        key={s.key}
                        title={`${s.label}: ${formatMs(s.ms)} ms`}
                        className={`h-full border-r border-background last:border-r-0 ${SEGMENT_FILL[s.key]}`}
                        style={{ width: `${percentOf(s.ms, total)}%` }}
                      />
                    ))}
                  </div>
                </div>
                <dl
                  aria-hidden="true"
                  className="grid grid-cols-2 gap-x-4 text-xs text-muted-foreground sm:grid-cols-4"
                >
                  {segments.map((s) => (
                    <div key={s.key} className="flex justify-between gap-2 sm:justify-start">
                      <dt>{s.label}</dt>
                      <dd className="font-mono tabular-nums">{formatMs(s.ms)}</dd>
                    </div>
                  ))}
                </dl>
              </li>
            );
          })}
        </ul>
      </div>
    </Block>
  );
}
