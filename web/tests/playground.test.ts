import { describe, expect, it } from "vitest";

import {
  BENCHMARK_DELAYS,
  PRESETS,
  SimulationSchema,
  addTimelines,
  offsets,
  percentile,
  reachedStages,
  recordedRun,
  segments,
  timelineFromTimings,
  validateDelays,
  type Timeline,
} from "@/lib/playground";
import type { ResultsDocument, TurnSample } from "@/lib/results";

const ideal: Timeline = {
  stt_first_partial: 100,
  stt_final: 200,
  llm_request: 200,
  llm_first_token: 500,
  tts_request: 550,
  tts_first_byte: 700,
  first_audio: 700,
};

function sample(
  harness: string,
  language: string,
  shift: number,
  run = 0,
  concurrency = 1,
): TurnSample {
  return {
    harness,
    language,
    utterance_id: `${language}-00`,
    run,
    concurrency,
    session: 0,
    stt_first_partial_ms: 100 + shift,
    stt_final_ms: 200 + shift,
    llm_request_ms: 200 + shift,
    llm_first_token_ms: 500 + shift,
    tts_request_ms: 550 + shift,
    tts_first_byte_ms: 700 + shift,
    first_audio_ms: 700 + shift,
    barge_in_ms: 800 + shift,
    stop_audio_ms: 801 + shift,
    cpu_ms: null,
    peak_rss_mb: null,
  };
}

function doc(samples: TurnSample[], meta: Partial<ResultsDocument["meta"]> = {}): ResultsDocument {
  return {
    schema_version: "3",
    meta: {
      created_at: "2026-12-01T00:00:00Z",
      commit: "abc1234",
      machine: "Linux x86_64, 2 CPUs",
      python: "3.12",
      clock: "monotonic",
      stt_mode: "batch",
      barge_in_after_ms: 100,
      resources: "off",
      runs: 3,
      warmup: 1,
      concurrency: [1],
      providers: { stt: "fake-stt", llm: "fake-llm", tts: "fake-tts" },
      ...meta,
    },
    groups: [],
    overhead: [],
    wer: [],
    samples,
  };
}

describe("validateDelays", () => {
  it("accepts every preset", () => {
    for (const preset of PRESETS) expect(validateDelays(preset.delays)).toHaveProperty("delays");
  });

  it("explains each invalid value", () => {
    const result = validateDelays({
      ...BENCHMARK_DELAYS,
      stt_first_partial_ms: 900,
      llm_first_token_ms: NaN,
      tts_first_byte_ms: 20_000,
    });
    expect(result).toHaveProperty("errors");
    const errors = "errors" in result ? result.errors : [];
    expect(errors).toContain("LLM first token must be a number");
    expect(errors).toContain("TTS first byte must be at most 10000 ms");
  });

  it("rejects a partial after the final", () => {
    const result = validateDelays({ ...BENCHMARK_DELAYS, stt_first_partial_ms: 900 });
    expect(result).toEqual({ errors: ["STT first partial cannot arrive after STT final"] });
  });
});

describe("percentile", () => {
  it("interpolates linearly like vbench.domain.stats", () => {
    expect(percentile([1, 2, 3, 4], 50)).toBe(2.5);
    expect(percentile([10], 95)).toBe(10);
    expect(() => percentile([], 50)).toThrow();
  });
});

describe("recordedRun", () => {
  const samples = [
    sample("livekit", "en", 15),
    sample("raw", "en", 1),
    sample("raw", "en", 3, 1),
    sample("pipecat", "en", 4),
    sample("raw", "ar", 2),
  ];

  it("takes per-stage p50 per harness and language, raw first", () => {
    const run = recordedRun(doc(samples));
    expect(run?.harnesses.map((h) => `${h.harness}/${h.language}`)).toEqual([
      "raw/en",
      "raw/ar",
      "pipecat/en",
      "livekit/en",
    ]);
    expect(run?.harnesses[0].p50.first_audio).toBe(702);
  });

  it("uses only the lowest concurrency level, like a single call", () => {
    const swept = [...samples, sample("raw", "en", 500, 0, 16), sample("livekit", "ar", 9, 0, 16)];
    const run = recordedRun(doc(swept, { concurrency: [1, 16] }));
    expect(run?.harnesses.map((h) => `${h.harness}/${h.language}`)).toEqual([
      "raw/en",
      "raw/ar",
      "pipecat/en",
      "livekit/en",
    ]);
    expect(run?.harnesses[0].p50.first_audio).toBe(702);
  });

  it("refuses runs it cannot offset against fakes", () => {
    expect(recordedRun(doc(samples, { clock: "virtual" }))).toBeNull();
    expect(recordedRun(doc(samples, { stt_mode: "streaming" }))).toBeNull();
    expect(recordedRun(doc(samples, { providers: { stt: "openai" } }))).toBeNull();
    expect(recordedRun(doc([sample("pipecat", "en", 4)]))).toBeNull();
  });
});

describe("timelines", () => {
  it("adds a harness's recorded offsets to a live turn", () => {
    const recorded = { ...ideal, tts_request: 560, tts_first_byte: 712, first_audio: 716 };
    const live = {
      ...ideal,
      llm_first_token: 1500,
      tts_request: 1550,
      tts_first_byte: 1700,
      first_audio: 1700,
    };
    const result = addTimelines(live, offsets(recorded, ideal));
    expect(result.first_audio).toBe(1716);
    expect(result.stt_final).toBe(200);
  });

  it("splits a turn into consecutive segments", () => {
    const parts = segments(ideal);
    expect(parts.map((p) => p.kind)).toEqual(["stt", "glue", "llm", "sentence", "tts", "output"]);
    expect(parts.at(-1)?.to).toBe(700);
    expect(parts.reduce((sum, p) => sum + (p.to - p.from), 0)).toBe(700);
  });

  it("draws a negative gap as zero", () => {
    const parts = segments({ ...ideal, llm_request: 150 });
    expect(parts[1]).toMatchObject({ from: 200, to: 200 });
  });

  it("reports the stages reached during playback", () => {
    expect(reachedStages(ideal, 0)).toEqual([]);
    expect(reachedStages(ideal, 520)).toEqual([
      "stt_first_partial",
      "stt_final",
      "llm_request",
      "llm_first_token",
    ]);
  });
});

describe("SimulationSchema", () => {
  it("parses what vbench.playground returns", () => {
    const ok = SimulationSchema.parse({
      ok: true,
      timings: {
        ...Object.fromEntries(Object.entries(ideal).map(([k, v]) => [`${k}_ms`, v])),
        barge_in_ms: 840,
        stop_audio_ms: 880,
      },
    });
    expect(ok.ok && timelineFromTimings(ok.timings)).toEqual(ideal);
    expect(SimulationSchema.parse({ ok: false, error: "bad" })).toEqual({
      ok: false,
      error: "bad",
    });
    expect(() => SimulationSchema.parse({ ok: true, timings: {} })).toThrow();
  });
});
