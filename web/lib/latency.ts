/** Pure helpers for the results page: filtering, sorting, breakdown segments, scales. */
import type { GroupResult, OverheadResult } from "@/lib/results";

export const STAGES = [
  { key: "stt_first_partial", label: "STT partial" },
  { key: "stt_final", label: "STT final" },
  { key: "llm_first_token", label: "LLM 1st token" },
  { key: "tts_first_byte", label: "TTS 1st byte" },
  { key: "first_audio", label: "First audio" },
] as const;

export type StageKey = (typeof STAGES)[number]["key"];
export type Percentile = "p50" | "p95";
export type LanguageFilter = "all" | (string & {});
export type SortDirection = "asc" | "desc";

/** A sortable column: a text column, or a stage (or glue) at a percentile. */
export type SortKey =
  | { kind: "text"; field: "harness" | "language" }
  | { kind: "stat"; stage: StageKey | "glue"; percentile: Percentile };

export interface SortState {
  key: SortKey;
  direction: SortDirection;
}

const PREFERRED_LANGUAGE_ORDER = ["en", "ar"];

/** Languages present in the data, en and ar first, then the rest alphabetically. */
export function languagesOf(items: readonly { language: string }[]): string[] {
  const found = [...new Set(items.map((i) => i.language))];
  const rank = (l: string) => {
    const i = PREFERRED_LANGUAGE_ORDER.indexOf(l);
    return i === -1 ? PREFERRED_LANGUAGE_ORDER.length : i;
  };
  return found.sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
}

export function filterByLanguage<T extends { language: string }>(
  items: readonly T[],
  language: LanguageFilter,
): T[] {
  return language === "all" ? [...items] : items.filter((i) => i.language === language);
}

/** The value of a stat column for a group, or undefined when the stage is missing. */
export function statValue(
  group: GroupResult,
  stage: StageKey | "glue",
  percentile: Percentile,
): number | undefined {
  const stats = stage === "glue" ? group.glue : group.stages[stage];
  if (!stats) return undefined;
  return percentile === "p50" ? stats.p50_ms : stats.p95_ms;
}

/** Stable sort; groups missing the sorted stage go last in either direction. */
export function sortGroups(groups: readonly GroupResult[], sort: SortState): GroupResult[] {
  const sign = sort.direction === "asc" ? 1 : -1;
  const { key } = sort;
  if (key.kind === "text") {
    return [...groups].sort((a, b) => sign * a[key.field].localeCompare(b[key.field]));
  }
  return [...groups].sort((a, b) => {
    const va = statValue(a, key.stage, key.percentile);
    const vb = statValue(b, key.stage, key.percentile);
    if (va === undefined || vb === undefined) {
      return (va === undefined ? 1 : 0) - (vb === undefined ? 1 : 0);
    }
    return sign * (va - vb);
  });
}

export function sameSortKey(a: SortKey, b: SortKey): boolean {
  if (a.kind === "text" && b.kind === "text") return a.field === b.field;
  if (a.kind === "stat" && b.kind === "stat") {
    return a.stage === b.stage && a.percentile === b.percentile;
  }
  return false;
}

/** Clicking the active column flips direction; a new column starts ascending. */
export function nextSort(current: SortState, clicked: SortKey): SortState {
  if (sameSortKey(current.key, clicked)) {
    return { key: clicked, direction: current.direction === "asc" ? "desc" : "asc" };
  }
  return { key: clicked, direction: "asc" };
}

export const SEGMENTS = [
  { key: "stt", label: "STT final" },
  { key: "llm", label: "LLM wait" },
  { key: "tts", label: "TTS wait" },
  { key: "output", label: "Output" },
] as const;

export type SegmentKey = (typeof SEGMENTS)[number]["key"];

export interface Segment {
  key: SegmentKey;
  label: string;
  ms: number;
}

/**
 * Split p50 time to first audio into consecutive segments:
 * STT final, LLM wait (llm_first_token - stt_final), TTS wait
 * (tts_first_byte - llm_first_token), output (first_audio - tts_first_byte).
 * Returns null when a needed stage is missing. Negative gaps are drawn as zero.
 */
export function breakdownSegments(group: GroupResult): Segment[] | null {
  const p50 = (k: StageKey) => group.stages[k]?.p50_ms;
  const sttFinal = p50("stt_final");
  const llm = p50("llm_first_token");
  const tts = p50("tts_first_byte");
  const audio = p50("first_audio");
  if (sttFinal === undefined || llm === undefined || tts === undefined || audio === undefined) {
    return null;
  }
  const values: Record<SegmentKey, number> = {
    stt: sttFinal,
    llm: llm - sttFinal,
    tts: tts - llm,
    output: audio - tts,
  };
  return SEGMENTS.map(({ key, label }) => ({ key, label, ms: Math.max(0, values[key]) }));
}

export function segmentsTotal(segments: readonly Segment[]): number {
  return segments.reduce((sum, s) => sum + s.ms, 0);
}

/** Width of a value as a percentage of a scale maximum, clamped to [0, 100]. */
export function percentOf(value: number, max: number): number {
  if (max <= 0 || !Number.isFinite(value)) return 0;
  return Math.min(100, Math.max(0, (value / max) * 100));
}

/** Symmetric scale for the diverging overhead bars: the largest absolute p50 or p95. */
export function overheadScale(rows: readonly OverheadResult[]): number {
  return rows.reduce((max, r) => Math.max(max, Math.abs(r.p50_ms), Math.abs(r.p95_ms)), 0);
}

export function formatMs(value: number | undefined): string {
  return value === undefined ? "–" : value.toFixed(1);
}

export function formatSignedMs(value: number): string {
  const fixed = value.toFixed(1);
  return value > 0 ? `+${fixed}` : fixed === "-0.0" ? "0.0" : fixed;
}

/** Shared scale for the breakdown bars: the largest p50 time to first audio. */
export function breakdownScale(groups: readonly GroupResult[]): number {
  return groups.reduce((max, g) => {
    const segments = breakdownSegments(g);
    return segments ? Math.max(max, segmentsTotal(segments)) : max;
  }, 0);
}

/** Concurrency levels present in the data, ascending. */
export function concurrencyLevels(items: readonly { concurrency: number }[]): number[] {
  return [...new Set(items.map((i) => i.concurrency))].sort((a, b) => a - b);
}

/** The lowest level: the one the per-stage sections describe. 1 when there is no data. */
export function baseLevel(items: readonly { concurrency: number }[]): number {
  return concurrencyLevels(items)[0] ?? 1;
}

export function atLevel<T extends { concurrency: number }>(
  items: readonly T[],
  level: number,
): T[] {
  return items.filter((i) => i.concurrency === level);
}

/** One row of the concurrency sweep: time to first audio and overhead at one level. */
export interface SweepRow {
  harness: string;
  language: string;
  concurrency: number;
  turns: number;
  p50_ms: number;
  p95_ms: number;
  /** Null for the raw baseline, which overhead is measured against. */
  overhead: { p50_ms: number; p95_ms: number } | null;
}

/** Every group with time to first audio, by harness, then language, then level. */
export function sweepRows(
  groups: readonly GroupResult[],
  overhead: readonly OverheadResult[],
): SweepRow[] {
  const key = (h: string, l: string, c: number) => `${h}\u0000${l}\u0000${c}`;
  const extra = new Map(overhead.map((o) => [key(o.harness, o.language, o.concurrency), o]));
  return groups
    .flatMap((g) => {
      const first = g.stages.first_audio;
      if (!first) return [];
      const o = extra.get(key(g.harness, g.language, g.concurrency));
      return [
        {
          harness: g.harness,
          language: g.language,
          concurrency: g.concurrency,
          turns: first.n,
          p50_ms: first.p50_ms,
          p95_ms: first.p95_ms,
          overhead: o ? { p50_ms: o.p50_ms, p95_ms: o.p95_ms } : null,
        },
      ];
    })
    .sort(
      (a, b) =>
        a.harness.localeCompare(b.harness) ||
        a.language.localeCompare(b.language) ||
        a.concurrency - b.concurrency,
    );
}
