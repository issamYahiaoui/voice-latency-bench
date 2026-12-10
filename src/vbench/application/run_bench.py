"""Use case: run every harness over the corpus and summarise the timings."""

from __future__ import annotations

import asyncio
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

    def on_turn(
        self, harness: str, language: str, timings: TurnTimings, concurrency: int = 1
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class BenchPlan:
    """What to run. `harnesses` maps a name to a factory that builds one fresh session."""

    harnesses: Sequence[tuple[str, PipelineFactory]]
    corpus: Sequence[Utterance]
    languages: Sequence[Language]
    runs: int
    warmup: int
    meter: ResourceMeter | None = None
    concurrency: Sequence[int] = (1,)


@dataclass(frozen=True, slots=True)
class _Turn:
    """One measured turn, with resource readings taken just before and just after it."""

    utterance: Utterance
    timings: TurnTimings
    usage: tuple[ResourceUsage, ResourceUsage] | None
    session: int = 0
    run: int = 0


def _stats(summary: Summary) -> StageStats:
    return StageStats(n=summary.n, p50_ms=summary.p50, p95_ms=summary.p95, mean_ms=summary.mean)


def _sample(harness: str, concurrency: int, turn: _Turn) -> TurnSample:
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
        run=turn.run,
        concurrency=concurrency,
        session=turn.session,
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


@dataclass(frozen=True, slots=True)
class _Session:
    """One of the concurrent sessions of a level: its own pipeline, and its place in the corpus."""

    index: int
    pipeline: VoicePipeline

    def utterance(self, utterances: Sequence[Utterance], turn: int) -> Utterance:
        # Sessions start at different utterances, so concurrent turns differ like real calls.
        return utterances[(turn + self.index) % len(utterances)]


async def _warm_up(session: _Session, utterances: Sequence[Utterance], warmup: int) -> None:
    for i in range(warmup):
        await session.pipeline.run(session.utterance(utterances, i))


async def _measure_session(
    session: _Session,
    utterances: Sequence[Utterance],
    runs: int,
    meter: ResourceMeter | None,
) -> list[_Turn]:
    measured: list[_Turn] = []
    for i in range(runs):
        utterance = session.utterance(utterances, i)
        before = meter.sample() if meter else None
        timings = await session.pipeline.run(utterance)
        usage = (before, meter.sample()) if meter and before else None
        measured.append(_Turn(utterance, timings, usage, session.index, i))
    return measured


async def _measure(
    sessions: Sequence[_Session],
    utterances: Sequence[Utterance],
    plan: BenchPlan,
) -> list[_Turn]:
    """Warm every session up, then measure them all at once; turns in session order.

    `getrusage` reads the whole process, so a turn's CPU time is only its own when no other
    turn overlaps it: resources are measured at a concurrency of 1 only.
    """
    await asyncio.gather(*(_warm_up(s, utterances, plan.warmup) for s in sessions))
    meter = plan.meter if len(sessions) == 1 else None
    per_session = await asyncio.gather(
        *(_measure_session(s, utterances, plan.runs, meter) for s in sessions)
    )
    return [turn for turns in per_session for turn in turns]


async def _run_level(
    harness: str,
    factory: PipelineFactory,
    concurrency: int,
    plan: BenchPlan,
    observer: TurnObserver | None,
) -> tuple[list[GroupResult], list[TurnSample]]:
    groups: list[GroupResult] = []
    samples: list[TurnSample] = []
    sessions = [_Session(i, factory()) for i in range(concurrency)]
    try:
        for language in plan.languages:
            utterances = [u for u in plan.corpus if u.language == language]
            if not utterances:
                continue
            measured = await _measure(sessions, utterances, plan)
            timings = [t.timings for t in measured]
            if observer:
                for t in timings:
                    observer.on_turn(harness, language.value, t, concurrency)
            samples += [_sample(harness, concurrency, t) for t in measured]
            stages = summarize_stages(timings)
            groups.append(
                GroupResult(
                    harness=harness,
                    language=language.value,
                    concurrency=concurrency,
                    stages={s.value: _stats(v) for s, v in stages.items()},
                    glue=_stats(summarize_glue(timings)),
                    stop=_stats(summarize_stop(timings)),
                    resources=_resources(measured),
                )
            )
    finally:
        await asyncio.gather(*(s.pipeline.aclose() for s in sessions))
    return groups, samples


def _overhead(groups: Sequence[GroupResult]) -> list[OverheadResult]:
    """Overhead against the raw baseline at the same level, levels in ascending order."""
    result: list[OverheadResult] = []
    for level in sorted({g.concurrency for g in groups}):
        first_audio = {
            (g.harness, g.language): _summary(g.stages[Stage.FIRST_AUDIO.value])
            for g in groups
            if g.concurrency == level
        }
        result += [
            OverheadResult(
                harness=o.harness,
                language=o.language,
                concurrency=level,
                p50_ms=o.p50_ms,
                p95_ms=o.p95_ms,
            )
            for o in overhead_against_baseline(first_audio)
        ]
    return result


def _summary(stats: StageStats) -> Summary:
    return Summary(n=stats.n, p50=stats.p50_ms, p95=stats.p95_ms, mean=stats.mean_ms)


async def run_bench(
    plan: BenchPlan,
    meta: RunMeta,
    wer: list[WerResult],
    observer: TurnObserver | None = None,
) -> ResultsDocument:
    """Every harness at every concurrency level, in ascending order of level."""
    samples: list[TurnSample] = []
    groups: list[GroupResult] = []
    for harness, factory in plan.harnesses:
        for concurrency in sorted(plan.concurrency):
            level_groups, level_samples = await _run_level(
                harness, factory, concurrency, plan, observer
            )
            groups += level_groups
            samples += level_samples
    return ResultsDocument(
        meta=meta, groups=groups, overhead=_overhead(groups), wer=wer, samples=samples
    )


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
