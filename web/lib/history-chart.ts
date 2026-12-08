/** Pure helpers for the history chart. No Node imports: the chart renders in the browser. */
import type { ReleaseSummary } from "@/lib/history";

/** One line of the chart: a harness in a language, its p50 time to first audio per release. */
export interface HistorySeries {
  harness: string;
  language: string;
  /** One entry per release, in release order; null where the release did not run it. */
  values: (number | null)[];
}

/** Lines per harness for one language, in the order harnesses first appear. */
export function seriesFor(releases: readonly ReleaseSummary[], language: string): HistorySeries[] {
  const harnesses: string[] = [];
  for (const release of releases) {
    for (const point of release.points) {
      if (point.language === language && !harnesses.includes(point.harness)) {
        harnesses.push(point.harness);
      }
    }
  }
  return harnesses.map((harness) => ({
    harness,
    language,
    values: releases.map(
      (r) =>
        r.points.find((p) => p.harness === harness && p.language === language)
          ?.first_audio_p50_ms ?? null,
    ),
  }));
}

/** A y range that holds every value, padded and rounded out to whole steps of `step` ms. */
export function valueRange(
  series: readonly HistorySeries[],
  step = 5,
): { min: number; max: number } | null {
  const values = series.flatMap((s) => s.values).filter((v): v is number => v !== null);
  if (values.length === 0) return null;
  const min = Math.floor(Math.min(...values) / step) * step;
  let max = Math.ceil(Math.max(...values) / step) * step;
  if (max === min) max = min + step;
  return { min, max };
}

/** Evenly spaced tick values from min to max inclusive, at most `count` of them. */
export function ticks(range: { min: number; max: number }, count = 5): number[] {
  const span = range.max - range.min;
  const raw = span / Math.max(1, count - 1);
  const nice = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500].find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(range.min / nice) * nice; v <= range.max + 1e-9; v += nice) out.push(v);
  return out;
}

/**
 * Pixel positions for direct labels at the end of each line: each label stays as close to its
 * line as it can while keeping `gap` px from its neighbours and inside [0, height].
 */
export function spreadLabels(targets: readonly number[], gap: number, height: number): number[] {
  const order = targets.map((y, i) => ({ y, i })).sort((a, b) => a.y - b.y);
  const placed = order.map((o) => o.y);
  for (let k = 1; k < placed.length; k++) {
    placed[k] = Math.max(placed[k]!, placed[k - 1]! + gap);
  }
  const last = placed.length - 1;
  if (last >= 0 && placed[last]! > height) {
    placed[last] = height;
    for (let k = last - 1; k >= 0; k--) placed[k] = Math.min(placed[k]!, placed[k + 1]! - gap);
  }
  const out = new Array<number>(targets.length);
  order.forEach((o, k) => (out[o.i] = Math.max(0, placed[k]!)));
  return out;
}
