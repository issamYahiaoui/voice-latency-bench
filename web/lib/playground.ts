/**
 * Pure logic for the playground: provider delays, recorded harness offsets, timelines.
 *
 * The live part of a timeline comes from `vbench.playground` running in Pyodide: one turn
 * of the raw pipeline against fake providers on virtual time, where harness code costs
 * nothing. Each harness's own cost is recorded: the p50 of every stage in the benchmark
 * run minus the same stage computed live with the benchmark's provider delays. A timeline
 * is the live turn plus those recorded offsets.
 */
import { z } from "zod";

import { atLevel, baseLevel } from "@/lib/latency";
import type { ResultsDocument, TurnSample } from "@/lib/results";

export const MAX_DELAY_MS = 10_000;

const delay = (label: string) =>
  z
    .number({ error: `${label} must be a number` })
    .min(0, { error: `${label} cannot be negative` })
    .max(MAX_DELAY_MS, { error: `${label} must be at most ${MAX_DELAY_MS} ms` });

export const DelaysSchema = z
  .strictObject({
    stt_first_partial_ms: delay("STT first partial"),
    stt_final_ms: delay("STT final"),
    llm_first_token_ms: delay("LLM first token"),
    llm_token_interval_ms: delay("LLM token interval"),
    tts_first_byte_ms: delay("TTS first byte"),
  })
  .refine((d) => d.stt_first_partial_ms <= d.stt_final_ms, {
    error: "STT first partial cannot arrive after STT final",
    path: ["stt_first_partial_ms"],
  });

export type Delays = z.infer<typeof DelaysSchema>;
export type DelayKey = keyof Delays;

export const DELAY_FIELDS: { key: DelayKey; label: string; hint: string }[] = [
  { key: "stt_first_partial_ms", label: "STT first partial", hint: "first words recognised" },
  { key: "stt_final_ms", label: "STT final", hint: "endpointing: final transcript" },
  { key: "llm_first_token_ms", label: "LLM first token", hint: "after the request is sent" },
  { key: "llm_token_interval_ms", label: "LLM token interval", hint: "between streamed words" },
  { key: "tts_first_byte_ms", label: "TTS first byte", hint: "after the sentence is sent" },
];

/** The delays of the fake providers in `bench/overhead.yaml`, which the recorded run used. */
export const BENCHMARK_DELAYS: Delays = {
  stt_first_partial_ms: 100,
  stt_final_ms: 200,
  llm_first_token_ms: 300,
  llm_token_interval_ms: 10,
  tts_first_byte_ms: 150,
};

export const PRESETS: { id: string; label: string; delays: Delays }[] = [
  { id: "benchmark", label: "Benchmark delays", delays: BENCHMARK_DELAYS },
  {
    id: "fast",
    label: "Fast providers",
    delays: {
      stt_first_partial_ms: 60,
      stt_final_ms: 120,
      llm_first_token_ms: 150,
      llm_token_interval_ms: 8,
      tts_first_byte_ms: 80,
    },
  },
  {
    id: "slow-llm",
    label: "Slow LLM",
    delays: { ...BENCHMARK_DELAYS, llm_first_token_ms: 1200, llm_token_interval_ms: 40 },
  },
  {
    id: "slow-endpointing",
    label: "Slow endpointing",
    delays: { ...BENCHMARK_DELAYS, stt_first_partial_ms: 150, stt_final_ms: 700 },
  },
];

/** Readable messages for invalid delays, or null when they are valid. */
export function validateDelays(input: unknown): { delays: Delays } | { errors: string[] } {
  const result = DelaysSchema.safeParse(input);
  if (result.success) return { delays: result.data };
  return { errors: result.error.issues.map((i) => i.message) };
}

export const TIMELINE_STAGES = [
  "stt_first_partial",
  "stt_final",
  "llm_request",
  "llm_first_token",
  "tts_request",
  "tts_first_byte",
  "first_audio",
] as const;

export type TimelineStage = (typeof TIMELINE_STAGES)[number];
/** Milliseconds from end of user speech to each stage of one turn. */
export type Timeline = Record<TimelineStage, number>;

/** The barge-in stages of a turn, which come after first audio and are not drawn here. */
const BARGE_IN_STAGES = ["barge_in", "stop_audio"] as const;

export const TimingsSchema = z.strictObject(
  Object.fromEntries(
    [...TIMELINE_STAGES, ...BARGE_IN_STAGES].map((s) => [`${s}_ms`, z.number()]),
  ) as Record<`${TimelineStage | (typeof BARGE_IN_STAGES)[number]}_ms`, z.ZodNumber>,
);

/** What `vbench.playground.simulate_turn_json` returns. */
export const SimulationSchema = z.discriminatedUnion("ok", [
  z.strictObject({ ok: z.literal(true), timings: TimingsSchema }),
  z.strictObject({ ok: z.literal(false), error: z.string() }),
]);

export function timelineFromTimings(timings: z.infer<typeof TimingsSchema>): Timeline {
  return Object.fromEntries(TIMELINE_STAGES.map((s) => [s, timings[`${s}_ms`]])) as Timeline;
}

/** Linear-interpolated percentile, the method `vbench.domain.stats.percentile` uses. */
export function percentile(values: readonly number[], q: number): number {
  if (values.length === 0) throw new Error("percentile of an empty sequence");
  const sorted = [...values].sort((a, b) => a - b);
  const rank = ((sorted.length - 1) * q) / 100;
  const low = Math.floor(rank);
  const high = Math.ceil(rank);
  return sorted[low] + (sorted[high] - sorted[low]) * (rank - low);
}

/** p50 of every stage over one harness and language's samples. */
export function p50Timeline(samples: readonly TurnSample[]): Timeline {
  return Object.fromEntries(
    TIMELINE_STAGES.map((s) => [
      s,
      percentile(
        samples.map((x) => x[`${s}_ms`]),
        50,
      ),
    ]),
  ) as Timeline;
}

export interface RecordedHarness {
  harness: string;
  language: string;
  /** p50 of each stage in the recorded benchmark run. */
  p50: Timeline;
}

export interface RecordedRun {
  commit: string;
  machine: string;
  createdAt: string;
  runs: number;
  harnesses: RecordedHarness[];
}

const HARNESS_ORDER = ["raw", "pipecat", "livekit"];

/**
 * The recorded run the playground can use: fake providers, batch STT, monotonic clock.
 * Anything else (real providers, streaming STT, virtual time) returns null. A playground turn is
 * one call, so only the lowest concurrency level is used.
 */
export function recordedRun(doc: ResultsDocument): RecordedRun | null {
  const { meta } = doc;
  const fakes = Object.values(meta.providers).every((name) => name.startsWith("fake-"));
  if (!fakes || meta.stt_mode !== "batch" || meta.clock !== "monotonic") return null;
  const turns = atLevel(doc.samples, baseLevel(doc.samples));
  const keys = [...new Set(turns.map((s) => `${s.harness}\u0000${s.language}`))];
  const harnesses = keys
    .map((key) => {
      const [harness, language] = key.split("\u0000");
      const samples = turns.filter((s) => s.harness === harness && s.language === language);
      return { harness, language, p50: p50Timeline(samples) };
    })
    .sort(
      (a, b) =>
        rank(HARNESS_ORDER, a.harness) - rank(HARNESS_ORDER, b.harness) ||
        a.harness.localeCompare(b.harness),
    );
  if (!harnesses.some((h) => h.harness === "raw")) return null;
  return {
    commit: meta.commit,
    machine: meta.machine,
    createdAt: meta.created_at,
    runs: meta.runs,
    harnesses,
  };
}

function rank(order: readonly string[], value: string): number {
  const i = order.indexOf(value);
  return i === -1 ? order.length : i;
}

/** Per-stage offset of a recorded harness over the same stage computed with zero glue. */
export function offsets(recorded: Timeline, ideal: Timeline): Timeline {
  return Object.fromEntries(TIMELINE_STAGES.map((s) => [s, recorded[s] - ideal[s]])) as Timeline;
}

export function addTimelines(a: Timeline, b: Timeline): Timeline {
  return Object.fromEntries(TIMELINE_STAGES.map((s) => [s, a[s] + b[s]])) as Timeline;
}

export type SegmentKind = "stt" | "glue" | "llm" | "sentence" | "tts" | "output";

export interface TimelineSegment {
  kind: SegmentKind;
  label: string;
  from: number;
  to: number;
}

const SEGMENT_SPANS: {
  kind: SegmentKind;
  label: string;
  from: TimelineStage | null;
  to: TimelineStage;
}[] = [
  { kind: "stt", label: "STT final", from: null, to: "stt_final" },
  { kind: "glue", label: "to LLM request", from: "stt_final", to: "llm_request" },
  { kind: "llm", label: "LLM first token", from: "llm_request", to: "llm_first_token" },
  { kind: "sentence", label: "first sentence", from: "llm_first_token", to: "tts_request" },
  { kind: "tts", label: "TTS first byte", from: "tts_request", to: "tts_first_byte" },
  { kind: "output", label: "to first audio", from: "tts_first_byte", to: "first_audio" },
];

/** Consecutive segments from end of speech to first audio; a negative gap is drawn as zero. */
export function segments(timeline: Timeline): TimelineSegment[] {
  return SEGMENT_SPANS.map(({ kind, label, from, to }) => {
    const start = from === null ? 0 : timeline[from];
    return { kind, label, from: start, to: Math.max(start, timeline[to]) };
  });
}

/** The stages reached by `elapsedMs` into the turn: for the play-back cursor. */
export function reachedStages(timeline: Timeline, elapsedMs: number): TimelineStage[] {
  return TIMELINE_STAGES.filter((s) => timeline[s] <= elapsedMs);
}
