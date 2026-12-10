import type { GroupResult, OverheadResult } from "@/lib/results";

const stat = (p50: number, p95 = p50) => ({ n: 30, p50_ms: p50, p95_ms: p95, mean_ms: p50 });

export function group(
  harness: string,
  language: string,
  [partial, final, llm, tts, audio]: [number, number, number, number, number],
  glue = 50,
  concurrency = 1,
): GroupResult {
  return {
    harness,
    language,
    concurrency,
    stages: {
      stt_first_partial: stat(partial),
      stt_final: stat(final),
      llm_first_token: stat(llm),
      tts_first_byte: stat(tts),
      first_audio: stat(audio, audio + 10),
    },
    glue: stat(glue),
    stop: stat(1, 2),
    resources: null,
  };
}

export function overhead(
  harness: string,
  language: string,
  p50: number,
  p95: number,
  concurrency = 1,
): OverheadResult {
  return { harness, language, concurrency, p50_ms: p50, p95_ms: p95 };
}
