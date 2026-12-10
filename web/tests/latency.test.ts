import { describe, expect, it } from "vitest";

import {
  atLevel,
  baseLevel,
  breakdownScale,
  concurrencyLevels,
  breakdownSegments,
  filterByLanguage,
  formatMs,
  formatSignedMs,
  languagesOf,
  nextSort,
  overheadScale,
  percentOf,
  sweepRows,
  segmentsTotal,
  sortGroups,
  type SortState,
} from "@/lib/latency";

import { group, overhead } from "./fixtures";

const raw = group("raw", "en", [100, 200, 500, 700, 720]);
const pipecat = group("pipecat", "en", [100, 200, 520, 730, 760], 90);
const livekit = group("livekit", "ar", [110, 230, 540, 760, 800], 70);
const groups = [raw, pipecat, livekit];
const names = (gs: { harness: string }[]) => gs.map((g) => g.harness);

describe("languagesOf and filterByLanguage", () => {
  it("lists en and ar first, then others alphabetically", () => {
    expect(languagesOf([{ language: "fr" }, { language: "ar" }, { language: "en" }])).toEqual([
      "en",
      "ar",
      "fr",
    ]);
  });

  it("filters by language, all keeps everything", () => {
    expect(names(filterByLanguage(groups, "ar"))).toEqual(["livekit"]);
    expect(filterByLanguage(groups, "all")).toHaveLength(3);
  });
});

describe("sortGroups", () => {
  it("sorts by a stage percentile in both directions", () => {
    const asc: SortState = {
      key: { kind: "stat", stage: "first_audio", percentile: "p50" },
      direction: "asc",
    };
    expect(names(sortGroups(groups, asc))).toEqual(["raw", "pipecat", "livekit"]);
    expect(names(sortGroups(groups, { ...asc, direction: "desc" }))).toEqual([
      "livekit",
      "pipecat",
      "raw",
    ]);
  });

  it("sorts by glue and by text columns", () => {
    const glue: SortState = {
      key: { kind: "stat", stage: "glue", percentile: "p95" },
      direction: "desc",
    };
    expect(names(sortGroups(groups, glue))).toEqual(["pipecat", "livekit", "raw"]);
    const byName: SortState = { key: { kind: "text", field: "harness" }, direction: "asc" };
    expect(names(sortGroups(groups, byName))).toEqual(["livekit", "pipecat", "raw"]);
  });

  it("puts groups missing the stage last and does not mutate input", () => {
    const partial = { ...raw, harness: "partial", stages: {} };
    const input = [partial, pipecat, raw];
    for (const direction of ["asc", "desc"] as const) {
      const sorted = sortGroups(input, {
        key: { kind: "stat", stage: "stt_final", percentile: "p50" },
        direction,
      });
      expect(sorted.at(-1)?.harness).toBe("partial");
    }
    expect(names(input)).toEqual(["partial", "pipecat", "raw"]);
  });

  it("nextSort flips the active column and starts a new one ascending", () => {
    const key = { kind: "stat", stage: "stt_final", percentile: "p50" } as const;
    const first = nextSort({ key: { kind: "text", field: "harness" }, direction: "desc" }, key);
    expect(first.direction).toBe("asc");
    expect(nextSort(first, key).direction).toBe("desc");
  });
});

describe("breakdownSegments", () => {
  it("splits p50 time to first audio into STT, LLM wait, TTS wait and output", () => {
    const segments = breakdownSegments(raw);
    expect(segments?.map((s) => [s.key, s.ms])).toEqual([
      ["stt", 200],
      ["llm", 300],
      ["tts", 200],
      ["output", 20],
    ]);
    expect(segmentsTotal(segments ?? [])).toBe(720);
  });

  it("clamps negative gaps to zero", () => {
    const odd = group("odd", "en", [100, 200, 150, 700, 700]);
    expect(breakdownSegments(odd)?.find((s) => s.key === "llm")?.ms).toBe(0);
  });

  it("returns null when a stage is missing", () => {
    const stages = { ...raw.stages };
    delete stages.first_audio;
    expect(breakdownSegments({ ...raw, stages })).toBeNull();
  });

  it("breakdownScale is the largest total", () => {
    expect(breakdownScale(groups)).toBe(800);
    expect(breakdownScale([])).toBe(0);
  });
});

describe("scales and formatting", () => {
  it("percentOf clamps and handles a zero scale", () => {
    expect(percentOf(50, 200)).toBe(25);
    expect(percentOf(300, 200)).toBe(100);
    expect(percentOf(-1, 200)).toBe(0);
    expect(percentOf(5, 0)).toBe(0);
  });

  it("overheadScale is the largest absolute p50 or p95", () => {
    expect(overheadScale([overhead("a", "en", 12, 20), overhead("b", "ar", -35, -5)])).toBe(35);
    expect(overheadScale([])).toBe(0);
  });

  it("formats milliseconds", () => {
    expect(formatMs(12.345)).toBe("12.3");
    expect(formatMs(undefined)).toBe("–");
    expect(formatSignedMs(4)).toBe("+4.0");
    expect(formatSignedMs(-4)).toBe("-4.0");
    expect(formatSignedMs(-0.01)).toBe("0.0");
  });
});

describe("concurrency levels", () => {
  const groups = [
    group("raw", "en", [100, 200, 500, 650, 700], 50, 16),
    group("raw", "en", [100, 200, 500, 650, 700], 50, 4),
    group("pipecat", "en", [100, 200, 500, 650, 705], 50, 4),
    group("pipecat", "en", [100, 200, 500, 650, 760], 50, 16),
  ];
  const rows = [overhead("pipecat", "en", 5, 6, 4), overhead("pipecat", "en", 60, 70, 16)];

  it("finds the levels, the lowest one, and the items at a level", () => {
    expect(concurrencyLevels(groups)).toEqual([4, 16]);
    expect(baseLevel(groups)).toBe(4);
    expect(baseLevel([])).toBe(1);
    expect(atLevel(groups, 4).map((g) => g.harness)).toEqual(["raw", "pipecat"]);
  });

  it("builds sweep rows by harness, language and level, with overhead at the same level", () => {
    const sweep = sweepRows(groups, rows);
    expect(sweep.map((r) => `${r.harness}/${r.concurrency}`)).toEqual([
      "pipecat/4",
      "pipecat/16",
      "raw/4",
      "raw/16",
    ]);
    expect(sweep[1]).toMatchObject({ p50_ms: 760, p95_ms: 770, turns: 30 });
    expect(sweep[1].overhead).toEqual({ p50_ms: 60, p95_ms: 70 });
    expect(sweep[2].overhead).toBeNull();
  });
});
