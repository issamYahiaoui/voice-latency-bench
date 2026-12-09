"""Use case: run every harness over the corpus and summarise the timings."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from vbench.application.ports import (
    ResourceMeter,
    SpeechToText,
    StreamingSpeechToText,
    VoicePipeline,
)
from vbench.application.results import (
    GroupResult,
    OverheadResult,
    ResourceStats,
    ResultsDocument,
    RunMeta,
    StageStats,
    TurnSample,
    WerResult,
)
from vbench.application.speech import final_transcript
from vbench.domain.corpus import Language, Utterance
from vbench.domain.overhead import overhead_against_baseline
from vbench.domain.resources import ResourceUsage, cpu_ms_between, peak_rss_growth_mb
from vbench.domain.stats import Summary, summarize_glue, summarize_stages, summarize_stop
from vbench.domain.timings import Stage, TurnTimings
from vbench.domain.wer import word_error_rate

PipelineFactory = Callable[[], VoicePipeline]


class TurnObserver(Protocol):
    """Receives every measured turn, e.g. to export metrics."""

    def on_turn(self, harness: str, language: str, timings: TurnTimings) -> None: ...


@dataclass(frozen=True, slots=True)
class BenchPlan:
    harnesses: Sequence[tuple[str, PipelineFactory]]
    corpus: Sequence[Utterance]
    languages: Sequence[Language]
    runs: int
    warmup: int
    meter: ResourceMeter | None = None


@dataclass(frozen=True, slots=True)
class _Turn:
    """One measured turn, with resource readings taken just before and just after it."""

    utterance: Utterance
    timings: TurnTimings
    usage: tuple[ResourceUsage, ResourceUsage] | None


def _stats(summary: Summary) -> StageStats:
    return StageStats(n=summary.n, p50_ms=summary.p50, p95_ms=summary.p95, mean_ms=summary.mean)


def _sample(harness: str, run: int, turn: _Turn) -> TurnSample:
    stages = {f"{s.value}_ms": round(turn.timings.stage_ms(s), 3) for s in Stage}
    cpu_ms = peak_rss_mb = None
    if turn.usage:
        before, after = turn.usage
        cpu_ms = round(cpu_ms_between(before, after), 3)
        peak_rss_mb = round(after.peak_rss_mb, 3)
    return TurnSample(
        harness=harness,
        language=turn.utterance.language.value,
        utterance_id=turn.utterance.id,
        run=run,
        cpu_ms=cpu_ms,
        peak_rss_mb=peak_rss_mb,
        **stages,
    )


def _resources(turns: Sequence[_Turn]) -> ResourceStats | None:
    usages = [t.usage for t in turns if t.usage]
    if not usages or len(usages) != len(turns):
        return None
    cpu = Summary.of([cpu_ms_between(before, after) for before, after in usages])
    first, last = usages[0][0], usages[-1][1]
    return ResourceStats(
        cpu_ms=_stats(cpu),
        peak_rss_mb=round(last.peak_rss_mb, 3),
        peak_rss_growth_mb=round(peak_rss_growth_mb(first, last), 3),
    )


async def _measure(
    pipeline: VoicePipeline,
    utterances: Sequence[Utterance],
    plan: BenchPlan,
    observer: TurnObserver | None,
) -> list[_Turn]:
    runs, warmup, meter = plan.runs, plan.warmup, plan.meter
    for i in range(warmup):
        await pipeline.run(utterances[i % len(utterances)])
    measured: list[_Turn] = []
    for i in range(runs):
        utterance = utterances[i % len(utterances)]
        before = meter.sample() if meter else None
        timings = await pipeline.run(utterance)
        usage = (before, meter.sample()) if meter and before else None
        if observer:
            observer.on_turn(pipeline.harness, utterance.language.value, timings)
        measured.append(_Turn(utterance, timings, usage))
    return measured


async def run_bench(
    plan: BenchPlan,
    meta: RunMeta,
    wer: list[WerResult],
    observer: TurnObserver | None = None,
) -> ResultsDocument:
    samples: list[TurnSample] = []
    groups: list[GroupResult] = []
    first_audio: dict[tuple[str, str], Summary] = {}
    for harness, factory in plan.harnesses:
        pipeline = factory()
        try:
            for language in plan.languages:
                utterances = [u for u in plan.corpus if u.language == language]
                if not utterances:
                    continue
                measured = await _measure(pipeline, utterances, plan, observer)
                timings = [t.timings for t in measured]
                samples += [_sample(harness, i, t) for i, t in enumerate(measured)]
                stages = summarize_stages(timings)
                first_audio[(harness, language.value)] = stages[Stage.FIRST_AUDIO]
                groups.append(
                    GroupResult(
                        harness=harness,
                        language=language.value,
                        stages={s.value: _stats(v) for s, v in stages.items()},
                        glue=_stats(summarize_glue(timings)),
                        stop=_stats(summarize_stop(timings)),
                        resources=_resources(measured),
                    )
                )
        finally:
            await pipeline.aclose()
    overhead = [
        OverheadResult(harness=o.harness, language=o.language, p50_ms=o.p50_ms, p95_ms=o.p95_ms)
        for o in overhead_against_baseline(first_audio)
    ]
    return ResultsDocument(meta=meta, groups=groups, overhead=overhead, wer=wer, samples=samples)


async def measure_wer(
    stt: SpeechToText | StreamingSpeechToText,
    corpus: Sequence[Utterance],
    languages: Sequence[Language],
) -> list[WerResult]:
    """Word error rate of one STT provider per language, over the whole corpus."""
    results: list[WerResult] = []
    for language in languages:
        utterances = [u for u in corpus if u.language == language]
        if not utterances:
            continue
        hypotheses = [await final_transcript(stt, u.audio, language) for u in utterances]
        rate = word_error_rate([u.text for u in utterances], hypotheses)
        results.append(
            WerResult(stt=stt.name, language=language.value, wer=rate, utterances=len(utterances))
        )
    return results
