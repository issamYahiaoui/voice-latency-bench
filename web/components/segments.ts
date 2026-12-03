import type { SegmentKind } from "@/lib/playground";

/**
 * Fill for each chart segment. Neighbouring stages differ by lightness and by pattern, so the
 * charts read without colour; every bar also carries its numbers as text.
 */
export const SEGMENT_FILL: Record<SegmentKind, string> = {
  stt: "bg-seg-1",
  glue: "bg-seg-4 seg-dots",
  llm: "bg-seg-4 seg-hatch",
  sentence: "bg-seg-4 seg-hatch-light",
  tts: "bg-seg-3",
  output: "bg-seg-4 seg-outline",
};
