import { formatSignedMs, percentOf } from "@/lib/latency";
import type { OverheadResult } from "@/lib/results";

import { Block } from "./blocks/block";

/** One half-axis bar: grows right from the centre for positive values, left for negative. */
function DivergingBar({ value, scale, thick }: { value: number; scale: number; thick: boolean }) {
  const width = percentOf(Math.abs(value), scale) / 2;
  const side = value >= 0 ? { left: "50%" } : { right: "50%" };
  return (
    <div className={`relative w-full ${thick ? "h-3" : "h-1.5"}`}>
      <div
        className={`absolute top-0 h-full rounded-full ${value >= 0 ? "bg-foreground" : "seg-hatch border border-foreground"} ${thick ? "" : "opacity-60"}`}
        style={{ ...side, width: `${width}%` }}
      />
    </div>
  );
}

export function OverheadBars({ rows, scaleMs }: { rows: OverheadResult[]; scaleMs: number }) {
  if (rows.length === 0) {
    return (
      <p className="muted">
        No overhead rows for this selection. Overhead needs a harness other than the raw baseline in
        the same language.
      </p>
    );
  }
  return (
    <Block title={`overhead against raw, ms, scale ±${scaleMs.toFixed(1)}`}>
      <div className="chart">
        <p className="text-xs text-muted-foreground">
          Solid bars to the right: slower than raw. Hatched bars to the left: faster. Thick bar p50,
          thin bar p95.
        </p>
        <ul className="flex flex-col gap-6">
          {rows.map((r) => {
            const name = `${r.harness}, ${r.language}`;
            return (
              <li key={name} className="flex flex-col gap-2">
                <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
                  <span className="font-medium">{name}</span>
                  <span className="font-mono text-xs tabular-nums">
                    p50 {formatSignedMs(r.p50_ms)} ms · p95 {formatSignedMs(r.p95_ms)} ms
                  </span>
                </div>
                <div
                  role="img"
                  aria-label={`${name}: overhead against raw baseline, p50 ${formatSignedMs(r.p50_ms)} ms, p95 ${formatSignedMs(r.p95_ms)} ms.`}
                  className="relative flex flex-col gap-1 rounded-full border border-border px-1 py-1"
                >
                  <div
                    aria-hidden="true"
                    className="absolute inset-y-0 left-1/2 w-px bg-foreground/40"
                  />
                  <DivergingBar value={r.p50_ms} scale={scaleMs} thick />
                  <DivergingBar value={r.p95_ms} scale={scaleMs} thick={false} />
                </div>
              </li>
            );
          })}
        </ul>
      </div>
    </Block>
  );
}
