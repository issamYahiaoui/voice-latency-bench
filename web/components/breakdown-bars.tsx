import {
  SEGMENTS,
  breakdownSegments,
  formatMs,
  percentOf,
  segmentsTotal,
  type SegmentKey,
} from "@/lib/latency";
import type { GroupResult } from "@/lib/results";

const SEGMENT_CLASS: Record<SegmentKey, string> = {
  stt: "bg-seg-1",
  llm: "bg-seg-2",
  tts: "bg-seg-3",
  output: "bg-seg-4",
};

export function BreakdownBars({ groups, scaleMs }: { groups: GroupResult[]; scaleMs: number }) {
  if (groups.length === 0) {
    return <p className="text-sm text-muted-foreground">No groups for this language.</p>;
  }
  return (
    <div className="flex flex-col gap-5">
      <ul
        className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground"
        aria-label="Legend"
      >
        {SEGMENTS.map((s) => (
          <li key={s.key} className="flex items-center gap-1.5">
            <span
              aria-hidden="true"
              className={`inline-block size-3 rounded-sm ${SEGMENT_CLASS[s.key]}`}
            />
            {s.label}
          </li>
        ))}
      </ul>
      <ul className="flex flex-col gap-4">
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
            <li key={name} className="flex flex-col gap-1.5">
              <div className="flex items-baseline justify-between gap-2 text-sm">
                <span className="font-medium">{name}</span>
                <span className="font-mono text-xs tabular-nums">{formatMs(total)} ms</span>
              </div>
              <div
                role="img"
                aria-label={label}
                className="flex h-4 w-full overflow-hidden rounded-sm bg-muted"
              >
                <div className="flex h-full" style={{ width: `${percentOf(total, scaleMs)}%` }}>
                  {segments.map((s) => (
                    <div
                      key={s.key}
                      title={`${s.label}: ${formatMs(s.ms)} ms`}
                      className={`h-full ${SEGMENT_CLASS[s.key]}`}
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
  );
}
