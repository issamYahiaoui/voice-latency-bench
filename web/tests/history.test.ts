import path from "node:path";
import { describe, expect, it } from "vitest";

import {
  HistoryError,
  loadHistory,
  parseHistory,
  resolveHistoryPath,
  type ReleaseSummary,
} from "@/lib/history";
import { seriesFor, spreadLabels, ticks, valueRange } from "@/lib/history-chart";

const COMMITTED = path.resolve(import.meta.dirname, "../../results/history.json");

function release(version: string, points: [string, string, number][]): ReleaseSummary {
  return {
    version,
    commit: `c${version}`,
    created_at: "2026-12-07T08:00:00+00:00",
    runs: 30,
    stt_mode: "batch",
    providers: { stt: "fake-stt" },
    points: points.map(([harness, language, p50]) => ({
      harness,
      language,
      first_audio_p50_ms: p50,
      first_audio_p95_ms: p50 + 1,
      overhead_p50_ms: null,
      overhead_p95_ms: null,
    })),
  };
}

describe("HistoryDocumentSchema", () => {
  it("accepts the committed history written by `vbench history`", () => {
    const doc = loadHistory(COMMITTED);
    expect(doc.schema_version).toBe("1");
    expect(doc.releases.length).toBeGreaterThan(0);
    expect(doc.releases[0]?.points[0]?.first_audio_p50_ms).toBeTypeOf("number");
  });

  it("is empty when there is no file", () => {
    expect(loadHistory(null).releases).toEqual([]);
  });

  it("rejects unknown fields, bad versions and another schema version", () => {
    const ok = { releases: [release("0.1.0", [["raw", "en", 700]])] };
    expect(parseHistory(ok).releases).toHaveLength(1);
    expect(() => parseHistory({ ...ok, extra: 1 })).toThrowError(HistoryError);
    const bad = { releases: [{ ...release("0.1.0", []), version: "latest" }] };
    expect(() => parseHistory(bad, "h.json")).toThrowError(/h\.json[\s\S]*version/);
    expect(() => parseHistory({ ...ok, schema_version: "2" })).toThrowError(/schema_version/);
  });

  it("reports unreadable JSON clearly", () => {
    expect(() => loadHistory(path.resolve(import.meta.dirname, "missing.json"))).toThrowError(
      /Cannot read results history/,
    );
  });
});

describe("resolveHistoryPath", () => {
  const cwd = "/repo/web";
  it("prefers VBENCH_HISTORY and fails if it is missing", () => {
    expect(resolveHistoryPath({ VBENCH_HISTORY: "/h.json" }, cwd, () => true)).toBe("/h.json");
    expect(() => resolveHistoryPath({ VBENCH_HISTORY: "/h.json" }, cwd, () => false)).toThrowError(
      /VBENCH_HISTORY/,
    );
  });

  it("uses ../results/history.json when present, else nothing", () => {
    expect(resolveHistoryPath({}, cwd, () => true)).toBe("/repo/results/history.json");
    expect(resolveHistoryPath({}, cwd, () => false)).toBeNull();
  });
});

describe("chart helpers", () => {
  const releases = [
    release("0.1.0", [
      ["raw", "en", 702],
      ["pipecat", "en", 705],
    ]),
    release("0.2.0", [
      ["raw", "en", 701],
      ["livekit", "en", 717],
      ["raw", "ar", 703],
    ]),
  ];

  it("builds one series per harness in a language, with gaps where a release lacks it", () => {
    const series = seriesFor(releases, "en");
    expect(series.map((s) => s.harness)).toEqual(["raw", "pipecat", "livekit"]);
    expect(series[1]?.values).toEqual([705, null]);
    expect(series[2]?.values).toEqual([null, 717]);
    expect(seriesFor(releases, "fr")).toEqual([]);
  });

  it("rounds the value range out to whole steps", () => {
    expect(valueRange(seriesFor(releases, "en"))).toEqual({ min: 700, max: 720 });
    expect(valueRange(seriesFor(releases, "ar"))).toEqual({ min: 700, max: 705 });
    expect(valueRange([])).toBeNull();
  });

  it("places ticks on round values inside the range", () => {
    expect(ticks({ min: 700, max: 720 })).toEqual([700, 705, 710, 715, 720]);
    expect(ticks({ min: 700, max: 705 })).toEqual([700, 702, 704]);
  });

  it("keeps direct labels apart and inside the plot", () => {
    expect(spreadLabels([100, 104, 20], 16, 200)).toEqual([100, 116, 20]);
    expect(spreadLabels([195, 199], 16, 200)).toEqual([184, 200]);
    expect(spreadLabels([0], 16, 200)).toEqual([0]);
  });
});
