/**
 * The typed client for the results document (schema_version "3", and "2" before concurrency).
 *
 * Mirrors `src/vbench/application/results.py`: every Pydantic model there uses
 * `extra="forbid"`, so every object here is strict. The page reads the document
 * once, at build time; an invalid document fails the build.
 */
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { z } from "zod";

export const SCHEMA_VERSION = "3";
/** Versions the page can draw. Version 2 has no concurrency and reads as one level of 1. */
export const SCHEMA_VERSIONS = ["2", SCHEMA_VERSION] as const;

/** Concurrent sessions of a harness; absent in version 2 documents. */
const concurrency = z.int().min(1).default(1);

export const StageStatsSchema = z.strictObject({
  n: z.int(),
  p50_ms: z.number(),
  p95_ms: z.number(),
  mean_ms: z.number(),
});

export const TurnSampleSchema = z.strictObject({
  harness: z.string(),
  language: z.string(),
  utterance_id: z.string(),
  run: z.int(),
  concurrency,
  session: z.int().min(0).default(0),
  stt_first_partial_ms: z.number(),
  stt_final_ms: z.number(),
  llm_request_ms: z.number(),
  llm_first_token_ms: z.number(),
  tts_request_ms: z.number(),
  tts_first_byte_ms: z.number(),
  first_audio_ms: z.number(),
  barge_in_ms: z.number(),
  stop_audio_ms: z.number(),
  // Null, or absent in older documents, when the run did not measure resources.
  cpu_ms: z.number().nullable().default(null),
  peak_rss_mb: z.number().nullable().default(null),
});

/** CPU time per turn, and the process memory high-water mark, for one group. */
export const ResourceStatsSchema = z.strictObject({
  cpu_ms: StageStatsSchema,
  peak_rss_mb: z.number(),
  peak_rss_growth_mb: z.number(),
});

export const GroupResultSchema = z.strictObject({
  harness: z.string(),
  language: z.string(),
  concurrency,
  stages: z.record(z.string(), StageStatsSchema),
  glue: StageStatsSchema,
  /** Time to stop the reply's audio after the user talks over it. */
  stop: StageStatsSchema,
  resources: ResourceStatsSchema.nullable().default(null),
});

export const OverheadResultSchema = z.strictObject({
  harness: z.string(),
  language: z.string(),
  concurrency,
  p50_ms: z.number(),
  p95_ms: z.number(),
});

export const WerResultSchema = z.strictObject({
  stt: z.string(),
  language: z.string(),
  wer: z.number(),
  utterances: z.int(),
});

export const RunMetaSchema = z.strictObject({
  created_at: z.string(),
  commit: z.string(),
  machine: z.string(),
  python: z.string(),
  clock: z.string(),
  // Absent in documents written before streaming STT; Pydantic defaults it the same way.
  stt_mode: z.enum(["batch", "streaming"]).default("batch"),
  barge_in_after_ms: z.number(),
  resources: z.enum(["getrusage", "off"]).default("off"),
  runs: z.int(),
  warmup: z.int(),
  concurrency: z.array(z.int().min(1)).default([1]),
  providers: z.record(z.string(), z.string()),
});

export const ResultsDocumentSchema = z.strictObject({
  // results.py types this as `str` with a default. The page only knows how to draw
  // these versions, so any other version is rejected rather than misread.
  schema_version: z.enum(SCHEMA_VERSIONS).default(SCHEMA_VERSION),
  meta: RunMetaSchema,
  groups: z.array(GroupResultSchema),
  overhead: z.array(OverheadResultSchema),
  wer: z.array(WerResultSchema),
  samples: z.array(TurnSampleSchema),
});

export type StageStats = z.infer<typeof StageStatsSchema>;
export type TurnSample = z.infer<typeof TurnSampleSchema>;
export type ResourceStats = z.infer<typeof ResourceStatsSchema>;
export type GroupResult = z.infer<typeof GroupResultSchema>;
export type OverheadResult = z.infer<typeof OverheadResultSchema>;
export type WerResult = z.infer<typeof WerResultSchema>;
export type RunMeta = z.infer<typeof RunMetaSchema>;
export type ResultsDocument = z.infer<typeof ResultsDocumentSchema>;

export class ResultsError extends Error {
  override name = "ResultsError";
}

/** Validate an already-parsed JSON value; throws ResultsError naming every bad field. */
export function parseResults(data: unknown, source = "results"): ResultsDocument {
  const result = ResultsDocumentSchema.safeParse(data);
  if (!result.success) {
    throw new ResultsError(
      `${source} is not a valid vbench results document (schema_version ${SCHEMA_VERSIONS.join(" or ")}):\n` +
        z.prettifyError(result.error),
    );
  }
  return result.data;
}

export const DEFAULT_RESULTS_PATH = "../results/latest.json";
export const SAMPLE_RESULTS_PATH = "public/sample-results.json";

/**
 * Which file to read: `VBENCH_RESULTS` if set (it must exist), else
 * `../results/latest.json` if present, else the bundled sample.
 */
export function resolveResultsPath(
  env: Record<string, string | undefined> = process.env,
  cwd: string = process.cwd(),
  exists: (p: string) => boolean = existsSync,
): string {
  const override = env.VBENCH_RESULTS;
  if (override) {
    const resolved = path.resolve(cwd, override);
    if (!exists(resolved)) {
      throw new ResultsError(`VBENCH_RESULTS points to ${resolved}, which does not exist.`);
    }
    return resolved;
  }
  const latest = path.resolve(cwd, DEFAULT_RESULTS_PATH);
  return exists(latest) ? latest : path.resolve(cwd, SAMPLE_RESULTS_PATH);
}

/** Read and validate the results document. Called at build time only. */
export function loadResults(file: string = resolveResultsPath()): {
  doc: ResultsDocument;
  source: string;
} {
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(file, "utf8"));
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    throw new ResultsError(`Cannot read results JSON from ${file}: ${reason}`);
  }
  return { doc: parseResults(raw, file), source: file };
}
