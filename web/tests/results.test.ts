import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

import { ResultsError, loadResults, parseResults, resolveResultsPath } from "@/lib/results";

const SAMPLE = path.resolve(import.meta.dirname, "../public/sample-results.json");
const sample = (): Record<string, unknown> => JSON.parse(readFileSync(SAMPLE, "utf8"));

describe("ResultsDocumentSchema", () => {
  it("accepts the bundled sample produced by `vbench run`", () => {
    const { doc } = loadResults(SAMPLE);
    expect(doc.schema_version).toBe("2");
    expect(doc.groups.length).toBeGreaterThan(0);
    expect(doc.groups[0]?.stages.first_audio?.p50_ms).toBeTypeOf("number");
    expect(doc.groups[0]?.stop.p50_ms).toBeTypeOf("number");
    expect(doc.meta.barge_in_after_ms).toBeTypeOf("number");
  });

  it("defaults schema_version to 3 like the Pydantic model", () => {
    const doc = sample();
    delete doc.schema_version;
    expect(parseResults(doc).schema_version).toBe("3");
  });

  it("reads a version 2 document as one level of a single session", () => {
    const doc = parseResults(sample());
    expect(doc.meta.concurrency).toEqual([1]);
    expect(doc.groups.every((g) => g.concurrency === 1)).toBe(true);
    expect(doc.overhead.every((o) => o.concurrency === 1)).toBe(true);
    expect(doc.samples[0]?.session).toBe(0);
  });

  it("accepts concurrency levels and rejects a level below 1", () => {
    const doc = sample() as { schema_version: string; groups: Record<string, unknown>[] };
    doc.schema_version = "3";
    doc.groups[0].concurrency = 16;
    expect(parseResults(doc).groups[0]?.concurrency).toBe(16);
    doc.groups[0].concurrency = 0;
    expect(() => parseResults(doc)).toThrowError(/concurrency/);
  });

  it("defaults stt_mode to batch and accepts streaming", () => {
    const doc = sample() as { meta: Record<string, unknown> };
    delete doc.meta.stt_mode;
    expect(parseResults(doc).meta.stt_mode).toBe("batch");
    doc.meta.stt_mode = "streaming";
    expect(parseResults(doc).meta.stt_mode).toBe("streaming");
    doc.meta.stt_mode = "chunked";
    expect(() => parseResults(doc)).toThrowError(/stt_mode/);
  });

  it("treats resources as not measured in documents written before them", () => {
    const doc = parseResults(sample());
    expect(doc.meta.resources).toBe("off");
    expect(doc.groups[0]?.resources).toBeNull();
    expect(doc.samples[0]?.cpu_ms).toBeNull();
    expect(doc.samples[0]?.peak_rss_mb).toBeNull();
  });

  it("accepts CPU and memory per group and per turn", () => {
    const doc = sample() as {
      meta: Record<string, unknown>;
      groups: Record<string, unknown>[];
      samples: Record<string, unknown>[];
    };
    doc.meta.resources = "getrusage";
    doc.groups[0]!.resources = {
      cpu_ms: { n: 30, p50_ms: 1.2, p95_ms: 2.5, mean_ms: 1.4 },
      peak_rss_mb: 180.5,
      peak_rss_growth_mb: 0.25,
    };
    doc.samples[0]!.cpu_ms = 1.1;
    doc.samples[0]!.peak_rss_mb = 180.5;
    const parsed = parseResults(doc);
    expect(parsed.groups[0]?.resources?.cpu_ms.p95_ms).toBe(2.5);
    expect(parsed.samples[0]?.cpu_ms).toBe(1.1);
    doc.meta.resources = "psutil";
    expect(() => parseResults(doc)).toThrowError(/resources/);
  });

  it("accepts overhead and wer rows", () => {
    const doc = {
      ...sample(),
      overhead: [{ harness: "pipecat", language: "en", p50_ms: 12.5, p95_ms: 20 }],
      wer: [{ stt: "fake-stt", language: "ar", wer: 0.125, utterances: 20 }],
    };
    expect(parseResults(doc).wer[0]?.utterances).toBe(20);
  });

  it("rejects a document with a missing field and names it", () => {
    const doc = sample();
    delete doc.meta;
    expect(() => parseResults(doc, "broken.json")).toThrowError(ResultsError);
    expect(() => parseResults(doc, "broken.json")).toThrowError(/broken\.json[\s\S]*meta/);
  });

  it("rejects unknown fields, mirroring extra=forbid", () => {
    const doc = sample();
    (doc.meta as Record<string, unknown>).extra = "nope";
    expect(() => parseResults(doc)).toThrowError(/extra/);
  });

  it("rejects wrong types and non-integer counts", () => {
    const bad = sample() as { groups: { glue: { n: unknown; p50_ms: unknown } }[] };
    bad.groups[0]!.glue.p50_ms = "fast";
    expect(() => parseResults(bad)).toThrowError(ResultsError);
    const fractional = sample() as { meta: { runs: number } };
    fractional.meta.runs = 30.5;
    expect(() => parseResults(fractional)).toThrowError(/runs/);
  });

  it("rejects another schema version", () => {
    expect(() => parseResults({ ...sample(), schema_version: "1" })).toThrowError(/schema_version/);
  });

  it("reports unreadable JSON clearly", () => {
    expect(() => loadResults(path.resolve(import.meta.dirname, "missing.json"))).toThrowError(
      /Cannot read results JSON/,
    );
  });
});

describe("resolveResultsPath", () => {
  const cwd = "/repo/web";

  it("prefers VBENCH_RESULTS and fails if it is missing", () => {
    expect(resolveResultsPath({ VBENCH_RESULTS: "/x.json" }, cwd, () => true)).toBe("/x.json");
    expect(() => resolveResultsPath({ VBENCH_RESULTS: "/x.json" }, cwd, () => false)).toThrowError(
      /VBENCH_RESULTS/,
    );
  });

  it("uses ../results/latest.json when present, else the sample", () => {
    expect(resolveResultsPath({}, cwd, () => true)).toBe("/repo/results/latest.json");
    expect(resolveResultsPath({}, cwd, () => false)).toBe("/repo/web/public/sample-results.json");
  });
});
