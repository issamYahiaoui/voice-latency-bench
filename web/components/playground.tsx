"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { Block } from "@/components/blocks/block";
import { DataTable } from "@/components/blocks/data-table";
import { JsonBlock } from "@/components/blocks/json-tree";
import { Choice } from "@/components/choice";
import { Section } from "@/components/section";
import { formatMs, formatSignedMs, percentOf } from "@/lib/latency";
import {
  BENCHMARK_DELAYS,
  DELAY_FIELDS,
  MAX_DELAY_MS,
  PRESETS,
  TIMELINE_STAGES,
  addTimelines,
  offsets,
  reachedStages,
  segments,
  validateDelays,
  type DelayKey,
  type Delays,
  type RecordedRun,
  type SegmentKind,
  type Timeline,
  type TimelineStage,
} from "@/lib/playground";
import { loadPythonRuntime, type PythonRuntime } from "@/lib/python-runtime";

import { SEGMENT_FILL } from "./segments";

type Runtime =
  | { state: "loading" }
  | { state: "ready"; runtime: PythonRuntime; ideal: Timeline }
  | { state: "failed"; error: string };

type DelayInputs = Record<DelayKey, string>;

const STAGE_LABEL: Record<TimelineStage, string> = {
  stt_first_partial: "STT first partial",
  stt_final: "STT final",
  llm_request: "LLM request",
  llm_first_token: "LLM first token",
  tts_request: "TTS request",
  tts_first_byte: "TTS first byte",
  first_audio: "First audio",
};

const PLAYBACK_SPEED = 0.25;

function inputsOf(delays: Delays): DelayInputs {
  return Object.fromEntries(
    DELAY_FIELDS.map(({ key }) => [key, String(delays[key])]),
  ) as DelayInputs;
}

function parseInputs(inputs: DelayInputs) {
  return validateDelays(
    Object.fromEntries(
      DELAY_FIELDS.map(({ key }) => [key, inputs[key].trim() === "" ? NaN : Number(inputs[key])]),
    ),
  );
}

function sameDelays(a: Delays, b: Delays): boolean {
  return DELAY_FIELDS.every(({ key }) => a[key] === b[key]);
}

interface Row {
  harness: string;
  timeline: Timeline;
}

function useRuntime(): Runtime {
  const [runtime, setRuntime] = useState<Runtime>({ state: "loading" });
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const loaded = await loadPythonRuntime();
        const ideal = await loaded.simulate(BENCHMARK_DELAYS);
        if (!ideal.ok) throw new Error(ideal.error);
        if (!cancelled) setRuntime({ state: "ready", runtime: loaded, ideal: ideal.timeline });
      } catch (err) {
        const message = err instanceof Error ? err.message : String(err);
        if (!cancelled) setRuntime({ state: "failed", error: message });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);
  return runtime;
}

function useLiveTurn(runtime: Runtime, delays: Delays | null) {
  const [live, setLive] = useState<{ delays: Delays; timeline: Timeline } | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (runtime.state !== "ready" || delays === null) return;
    let cancelled = false;
    runtime.runtime.simulate(delays).then(
      (result) => {
        if (cancelled) return;
        if (result.ok) {
          setLive({ delays, timeline: result.timeline });
          setError(null);
        } else {
          setError(result.error);
        }
      },
      (err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      },
    );
    return () => {
      cancelled = true;
    };
  }, [runtime, delays]);
  return { live, error };
}

function usePlayback(durationMs: number) {
  const [elapsed, setElapsed] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const frame = useRef<number | null>(null);

  const stop = () => {
    if (frame.current !== null) cancelAnimationFrame(frame.current);
    frame.current = null;
    setPlaying(false);
  };

  const play = () => {
    stop();
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setElapsed(durationMs);
      return;
    }
    const started = performance.now();
    const tick = (now: number) => {
      const t = Math.min(durationMs, (now - started) * PLAYBACK_SPEED);
      setElapsed(t);
      if (t < durationMs) {
        frame.current = requestAnimationFrame(tick);
      } else {
        frame.current = null;
        setPlaying(false);
      }
    };
    setPlaying(true);
    frame.current = requestAnimationFrame(tick);
  };

  useEffect(
    () => () => {
      if (frame.current !== null) cancelAnimationFrame(frame.current);
    },
    [],
  );
  return {
    elapsed,
    playing,
    play,
    pause: stop,
    reset: () => {
      stop();
      setElapsed(null);
    },
  };
}

export function Playground({ recorded }: { recorded: RecordedRun | null }) {
  const [inputs, setInputs] = useState<DelayInputs>(() => inputsOf(BENCHMARK_DELAYS));
  const languages = useMemo(
    () => [...new Set((recorded?.harnesses ?? []).map((h) => h.language))],
    [recorded],
  );
  const [language, setLanguage] = useState<string>(languages[0] ?? "en");
  const runtime = useRuntime();

  const parsed = useMemo(() => parseInputs(inputs), [inputs]);
  const delays = "delays" in parsed ? parsed.delays : null;
  const { live, error: pythonError } = useLiveTurn(runtime, delays);
  const errors = "errors" in parsed ? parsed.errors : pythonError ? [pythonError] : [];

  const atBenchmark = delays !== null && sameDelays(delays, BENCHMARK_DELAYS);
  const current = live && delays && sameDelays(live.delays, delays) ? live.timeline : null;
  const recordedHere = (recorded?.harnesses ?? []).filter((h) => h.language === language);

  let rows: Row[] = [];
  let source: "live" | "recorded" | "waiting" = "waiting";
  if (current && runtime.state === "ready") {
    source = "live";
    rows = recordedHere.length
      ? recordedHere.map((h) => ({
          harness: h.harness,
          timeline: addTimelines(current, offsets(h.p50, runtime.ideal)),
        }))
      : [{ harness: "raw (no recorded overhead)", timeline: current }];
  } else if (atBenchmark && recordedHere.length) {
    source = "recorded";
    rows = recordedHere.map((h) => ({ harness: h.harness, timeline: h.p50 }));
  }

  const scale = rows.reduce((max, r) => Math.max(max, r.timeline.first_audio), 0);
  const playback = usePlayback(scale);
  const rawFirstAudio = rows.find((r) => r.harness === "raw")?.timeline.first_audio;

  const setDelay = (key: DelayKey, value: string) => {
    playback.reset();
    setInputs((prev) => ({ ...prev, [key]: value }));
  };

  const activePreset = PRESETS.find((p) => delays && sameDelays(p.delays, delays))?.id ?? "";

  return (
    <>
      <RuntimeStatus runtime={runtime} />

      <Section
        id="inputs"
        title="Provider delays"
        description="Fake providers wait exactly this long. Pick a preset or set your own, in milliseconds."
      >
        <div className="stack gap-6">
          <div className="choices">
            <Choice
              label="Preset"
              value={activePreset}
              options={PRESETS.map((p) => ({ value: p.id, label: p.label }))}
              onChange={(id) => {
                const preset = PRESETS.find((p) => p.id === id);
                if (preset) {
                  playback.reset();
                  setInputs(inputsOf(preset.delays));
                }
              }}
            />
            {languages.length > 1 ? (
              <Choice
                label="Language"
                value={language}
                options={languages.map((l) => ({ value: l, label: l }))}
                onChange={(l) => {
                  playback.reset();
                  setLanguage(l);
                }}
              />
            ) : null}
          </div>
          <div className="delays">
            {DELAY_FIELDS.map(({ key, label, hint }) => (
              <div key={key} className="field">
                <label htmlFor={`${key}-number`} className="delay-label">
                  <span>{label}</span>
                  <span className="meta">{hint}</span>
                </label>
                <div className="delay-controls">
                  <input
                    type="range"
                    min={0}
                    max={2000}
                    step={10}
                    value={
                      Number.isFinite(Number(inputs[key])) ? Math.min(2000, Number(inputs[key])) : 0
                    }
                    onChange={(e) => setDelay(key, e.target.value)}
                    aria-label={`${label} slider, milliseconds`}
                  />
                  <input
                    id={`${key}-number`}
                    className="input"
                    type="number"
                    inputMode="decimal"
                    min={0}
                    max={MAX_DELAY_MS}
                    step={1}
                    value={inputs[key]}
                    onChange={(e) => setDelay(key, e.target.value)}
                  />
                  <span className="meta">ms</span>
                </div>
              </div>
            ))}
          </div>
          {errors.length ? (
            <div role="alert" className="out error stack gap-2">
              <span className="state fail">Invalid input</span>
              {errors.map((e) => (
                <p key={e}>{e}</p>
              ))}
            </div>
          ) : null}
        </div>
      </Section>

      <Section
        id="timeline"
        title="One turn, end of speech to first audio"
        description={<TimelineSource source={source} recorded={recorded} />}
      >
        {rows.length === 0 ? (
          <p className="muted" role="status">
            {runtime.state === "failed"
              ? "The Python runtime did not load, so only the recorded benchmark delays can be shown."
              : "Computing this turn in Python…"}
          </p>
        ) : (
          <div className="stack gap-6">
            <Block
              title="p50, ms"
              actions={
                <span className="block-acts">
                  <span className="clock" aria-live="off">
                    {playback.elapsed === null
                      ? `quarter speed, ${formatMs(scale)} ms`
                      : `${formatMs(playback.elapsed)} ms`}
                  </span>
                  <button
                    type="button"
                    className={`icon ${playback.playing ? "pause" : "play"}`}
                    aria-label={playback.playing ? "Pause" : "Play the turn"}
                    title={playback.playing ? "Pause" : "Play the turn"}
                    onClick={() => (playback.playing ? playback.pause() : playback.play())}
                  />
                </span>
              }
            >
              <div className="chart">
                <Legend />
                <ul className="flex flex-col gap-6" data-testid="timeline-rows">
                  {rows.map((row) => (
                    <TimelineRow
                      key={row.harness}
                      row={row}
                      scale={scale}
                      elapsed={playback.elapsed}
                      rawFirstAudio={rawFirstAudio}
                    />
                  ))}
                </ul>
              </div>
            </Block>
            <div className="pair">
              <StageTable rows={rows} />
              {source === "live" && current ? (
                <JsonBlock title="simulate() → raw timeline, ms" value={current} />
              ) : null}
            </div>
          </div>
        )}
      </Section>
    </>
  );
}

function RuntimeStatus({ runtime }: { runtime: Runtime }) {
  if (runtime.state === "failed") {
    return (
      <p role="alert" className="out error stack gap-2 runtime">
        <span className="state fail">Python did not load</span>
        <span>The Python runtime failed to load: {runtime.error}</span>
      </p>
    );
  }
  return (
    <p role="status" className="meta runtime" data-testid="runtime-status">
      {runtime.state === "loading"
        ? "Loading Python (Pyodide) and the vbench package in your browser…"
        : `Python ready: vbench ${runtime.runtime.vbenchVersion} on Pyodide ${runtime.runtime.pyodideVersion}, running in this tab.`}
    </p>
  );
}

function TimelineSource({
  source,
  recorded,
}: {
  source: "live" | "recorded" | "waiting";
  recorded: RecordedRun | null;
}) {
  const run = recorded
    ? `the recorded benchmark run (commit ${recorded.commit}, ${recorded.machine}, ${recorded.runs} turns per group)`
    : null;
  if (source === "recorded") {
    return <>Recorded p50 times from {run}. Python is still loading.</>;
  }
  return (
    <>
      Provider times computed live: the raw pipeline runs in your browser against fakes with your
      delays.
      {run ? (
        <>
          {" "}
          Each harness&apos;s own time is recorded, not live: its p50 per stage from {run}, minus
          the same stage with zero harness cost.
        </>
      ) : (
        <> No recorded run with fake providers is bundled, so harness overhead is not shown.</>
      )}
    </>
  );
}

function Legend() {
  const items: [SegmentKind, string][] = [
    ["stt", "STT"],
    ["glue", "Harness, to LLM"],
    ["llm", "LLM first token"],
    ["sentence", "First sentence"],
    ["tts", "TTS first byte"],
    ["output", "To first audio"],
  ];
  return (
    <ul
      className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground"
      aria-label="Legend"
    >
      {items.map(([kind, label]) => (
        <li key={kind} className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className={`inline-block h-3 w-6 rounded-full border border-line-strong ${SEGMENT_FILL[kind]}`}
          />
          {label}
        </li>
      ))}
    </ul>
  );
}

function TimelineRow({
  row,
  scale,
  elapsed,
  rawFirstAudio,
}: {
  row: Row;
  scale: number;
  elapsed: number | null;
  rawFirstAudio: number | undefined;
}) {
  const parts = segments(row.timeline);
  const reached = elapsed === null ? null : reachedStages(row.timeline, elapsed);
  const latest = reached?.at(-1);
  const overhead =
    rawFirstAudio !== undefined && row.harness !== "raw"
      ? row.timeline.first_audio - rawFirstAudio
      : undefined;
  const summary =
    `${row.harness}: ` +
    parts.map((p) => `${p.label} ${formatMs(p.to - p.from)} ms`).join(", ") +
    `; first audio at ${formatMs(row.timeline.first_audio)} ms.`;
  return (
    <li className="flex flex-col gap-2" data-harness={row.harness}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
        <span className="font-medium">{row.harness}</span>
        <span className="font-mono text-xs tabular-nums">
          <span data-testid="first-audio">{formatMs(row.timeline.first_audio)}</span> ms
          {overhead !== undefined ? (
            <span className="text-muted-foreground"> ({formatSignedMs(overhead)} vs raw)</span>
          ) : null}
        </span>
      </div>
      <div className="relative">
        <div
          role="img"
          aria-label={summary}
          className="flex h-5 w-full overflow-hidden rounded-full border border-border bg-background"
        >
          {parts.map((p) => (
            <div
              key={p.kind}
              className={`border-r border-background last:border-r-0 ${SEGMENT_FILL[p.kind]}`}
              style={{ width: `${percentOf(p.to - p.from, scale)}%` }}
              title={`${p.label}: ${formatMs(p.to - p.from)} ms`}
            />
          ))}
        </div>
        {elapsed !== null ? (
          <div
            aria-hidden="true"
            className="absolute -top-1 -bottom-1 w-0.5 bg-foreground outline outline-2 outline-background"
            style={{ left: `${percentOf(elapsed, scale)}%` }}
          />
        ) : null}
      </div>
      <dl
        aria-hidden="true"
        className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground"
      >
        {parts.map((p) => (
          <div key={p.kind} className="flex gap-2">
            <dt>{p.label}</dt>
            <dd className="font-mono tabular-nums">{formatMs(p.to - p.from)}</dd>
          </div>
        ))}
      </dl>
      {latest ? (
        <p className="text-xs text-muted-foreground">
          {elapsed !== null && elapsed >= row.timeline.first_audio ? (
            <span className="state ok">Speaking.</span>
          ) : (
            <>Reached: {STAGE_LABEL[latest]}</>
          )}
        </p>
      ) : null}
    </li>
  );
}

function StageTable({ rows }: { rows: Row[] }) {
  return (
    <Block title="stage times, ms">
      <DataTable
        caption="Time of each stage from end of speech, in milliseconds, per harness."
        columns={[
          { label: "Stage" },
          ...rows.map((r) => ({ label: r.harness, num: true, srSuffix: "milliseconds" })),
        ]}
        rows={TIMELINE_STAGES.map((stage, order) => [
          { value: order, display: STAGE_LABEL[stage] },
          ...rows.map((r) => ({ value: r.timeline[stage], display: formatMs(r.timeline[stage]) })),
        ])}
        rowKey={(row) => String(row[0].value)}
      />
    </Block>
  );
}
