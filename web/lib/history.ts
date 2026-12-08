/**
 * The typed client for the results history (`results/history.json`, schema_version "1").
 *
 * Mirrors `src/vbench/application/history.py`: one summary per release, oldest first. Like the
 * results document it is read once, at build time, and an invalid file fails the build.
 */
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { z } from "zod";

export const HISTORY_SCHEMA_VERSION = "1";

export const HarnessPointSchema = z.strictObject({
  harness: z.string(),
  language: z.string(),
  first_audio_p50_ms: z.number(),
  first_audio_p95_ms: z.number(),
  overhead_p50_ms: z.number().nullable().default(null),
  overhead_p95_ms: z.number().nullable().default(null),
});

export const ReleaseSummarySchema = z.strictObject({
  version: z.string().regex(/^\d+\.\d+\.\d+$/),
  commit: z.string(),
  created_at: z.string(),
  runs: z.int(),
  stt_mode: z.string(),
  providers: z.record(z.string(), z.string()),
  points: z.array(HarnessPointSchema),
});

export const HistoryDocumentSchema = z.strictObject({
  schema_version: z.literal(HISTORY_SCHEMA_VERSION).default(HISTORY_SCHEMA_VERSION),
  releases: z.array(ReleaseSummarySchema).default([]),
});

export type HarnessPoint = z.infer<typeof HarnessPointSchema>;
export type ReleaseSummary = z.infer<typeof ReleaseSummarySchema>;
export type HistoryDocument = z.infer<typeof HistoryDocumentSchema>;

export class HistoryError extends Error {
  override name = "HistoryError";
}

export function parseHistory(data: unknown, source = "history"): HistoryDocument {
  const result = HistoryDocumentSchema.safeParse(data);
  if (!result.success) {
    throw new HistoryError(
      `${source} is not a valid vbench results history (schema_version ${HISTORY_SCHEMA_VERSION}):\n` +
        z.prettifyError(result.error),
    );
  }
  return result.data;
}

export const DEFAULT_HISTORY_PATH = "../results/history.json";

/**
 * Which file to read: `VBENCH_HISTORY` if set (it must exist), else `../results/history.json`
 * if present, else none: a fresh clone without releases has no history yet.
 */
export function resolveHistoryPath(
  env: Record<string, string | undefined> = process.env,
  cwd: string = process.cwd(),
  exists: (p: string) => boolean = existsSync,
): string | null {
  const override = env.VBENCH_HISTORY;
  if (override) {
    const resolved = path.resolve(cwd, override);
    if (!exists(resolved)) {
      throw new HistoryError(`VBENCH_HISTORY points to ${resolved}, which does not exist.`);
    }
    return resolved;
  }
  const committed = path.resolve(cwd, DEFAULT_HISTORY_PATH);
  return exists(committed) ? committed : null;
}

/** Read and validate the history; an empty history when there is no file. Build time only. */
export function loadHistory(file: string | null = resolveHistoryPath()): HistoryDocument {
  if (file === null) return parseHistory({});
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(file, "utf8"));
  } catch (err) {
    const reason = err instanceof Error ? err.message : String(err);
    throw new HistoryError(`Cannot read results history from ${file}: ${reason}`);
  }
  return parseHistory(raw, file);
}
