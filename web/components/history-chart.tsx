import { formatMs } from "@/lib/latency";
import { seriesFor, spreadLabels, ticks, valueRange } from "@/lib/history-chart";
import type { ReleaseSummary } from "@/lib/history";

import { Block } from "./blocks/block";

/** Plot height in px. Labels are placed in pixels, so it is fixed. */
const PLOT_HEIGHT = 200;
const LABEL_GAP = 16;

/** Series differ by dash and lightness, never by hue, and each has a direct label. */
const STYLES = [
  { stroke: "var(--ink)", dash: undefined, marker: "dot" },
  { stroke: "var(--ink-secondary)", dash: "6 4", marker: "ring" },
  { stroke: "var(--ink-meta)", dash: "1 4", marker: "square" },
] as const;

const styleOf = (i: number) => STYLES[i % STYLES.length]!;

/** Line chart of p50 time to first audio per harness over releases, for one language. */
export function HistoryChart({
  releases,
  language,
}: {
  releases: ReleaseSummary[];
  language: string;
}) {
  const series = seriesFor(releases, language);
  const range = valueRange(series);
  if (!range || series.length === 0) {
    return <p className="muted">No releases with {language} results yet.</p>;
  }
  const n = releases.length;
  const x = (i: number) => (n === 1 ? 50 : (i / (n - 1)) * 100);
  const y = (v: number) => ((range.max - v) / (range.max - range.min)) * 100;
  const lastValues = series.map((s) => [...s.values].reverse().find((v) => v !== null) ?? null);
  const labelY = spreadLabels(
    lastValues.map((v) => (v === null ? 0 : (y(v) / 100) * PLOT_HEIGHT)),
    LABEL_GAP,
    PLOT_HEIGHT,
  );
  const summary =
    `p50 time to first audio in ${language} over ${n} releases, from ${releases[0]!.version} ` +
    `to ${releases[n - 1]!.version}. ` +
    series
      .map((s, i) => {
        const first = s.values.find((v) => v !== null);
        return `${s.harness}: ${formatMs(first ?? undefined)} to ${formatMs(lastValues[i] ?? undefined)} ms`;
      })
      .join("; ") +
    ".";

  return (
    <Block title={`${language} · p50 time to first audio by release, ms`}>
      <div className="chart">
        <div className="history" role="img" aria-label={summary}>
          <div className="history-y" aria-hidden="true">
            {ticks(range).map((t) => (
              <span key={t} style={{ top: `${y(t)}%` }}>
                {t}
              </span>
            ))}
          </div>
          <div className="history-plot" aria-hidden="true">
            {ticks(range).map((t) => (
              <div key={t} className="history-grid" style={{ top: `${y(t)}%` }} />
            ))}
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              {series.map((s, i) => {
                const points = s.values
                  .map((v, r) => (v === null ? null : `${x(r)},${y(v)}`))
                  .filter((p): p is string => p !== null)
                  .join(" ");
                return (
                  <polyline
                    key={s.harness}
                    points={points}
                    fill="none"
                    stroke={styleOf(i).stroke}
                    strokeWidth={2}
                    strokeDasharray={styleOf(i).dash}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    vectorEffect="non-scaling-stroke"
                  />
                );
              })}
            </svg>
            {series.flatMap((s, i) =>
              s.values.map((v, r) =>
                v === null ? null : (
                  <span
                    key={`${s.harness}-${r}`}
                    className={`history-mark ${styleOf(i).marker}`}
                    style={{ left: `${x(r)}%`, top: `${y(v)}%`, color: styleOf(i).stroke }}
                    title={`${s.harness} ${releases[r]!.version}: ${formatMs(v)} ms`}
                  />
                ),
              ),
            )}
          </div>
          <div className="history-labels" aria-hidden="true">
            {series.map((s, i) => (
              <span key={s.harness} style={{ top: `${labelY[i]}px`, color: styleOf(i).stroke }}>
                {s.harness}
              </span>
            ))}
          </div>
          <div className="history-x" aria-hidden="true">
            {releases.map((r, i) => (
              <span
                key={r.version}
                className={(n - 1 - i) % 2 === 0 ? undefined : "minor"}
                style={{ left: `${x(i)}%` }}
              >
                {r.version}
              </span>
            ))}
          </div>
        </div>
        <p className="text-xs text-muted-foreground">
          The axis starts at {range.min} ms, not zero, so small changes show.
        </p>
      </div>
    </Block>
  );
}
