import asyncio
import time
from collections.abc import AsyncIterator

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.harnesses.raw import RawPipeline
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.application.ports import Transcript
from vbench.application.report import render_markdown
from vbench.application.results import RunMeta
from vbench.application.run_bench import BenchPlan, measure_wer, run_bench
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.resources import ResourceUsage

LANGUAGES = [Language.EN, Language.AR]

META = RunMeta(
    created_at="t",
    commit="c",
    machine="m",
    python="p",
    clock="virtual",
    barge_in_after_ms=100,
    runs=4,
    warmup=1,
    providers={},
)


class StepMeter:
    """Each reading is 2 ms of CPU and 1 MiB of peak memory after the one before."""

    name = "step"

    def __init__(self) -> None:
        self.readings = 0

    def sample(self) -> ResourceUsage:
        self.readings += 1
        return ResourceUsage(
            cpu_ns=self.readings * 2_000_000, peak_rss_bytes=(100 + self.readings) * 1024 * 1024
        )


def _plan(meter: StepMeter | None = None) -> BenchPlan:
    clock = VirtualClock()
    providers = Providers(stt=FakeSTT(clock), llm=FakeLLM(clock), tts=FakeTTS(clock))
    corpus = [Utterance(f"{lang}-0", lang, "", AudioClip.silence(100)) for lang in LANGUAGES]
    slow = Providers(stt=FakeSTT(clock), llm=FakeLLM(clock, first_token_ms=340), tts=FakeTTS(clock))
    return BenchPlan(
        harnesses=[
            ("raw", lambda: RawPipeline(providers, clock)),
            ("slow", lambda: RawPipeline(slow, clock, harness="slow")),
        ],
        corpus=corpus,
        languages=LANGUAGES,
        runs=4,
        warmup=1,
        meter=meter,
    )


async def test_run_bench_summarises_groups_and_overhead() -> None:
    doc = await run_bench(_plan(), META, wer=[])
    assert [(g.harness, g.language) for g in doc.groups] == [
        ("raw", "en"),
        ("raw", "ar"),
        ("slow", "en"),
        ("slow", "ar"),
    ]
    assert len(doc.samples) == 16
    assert {(o.harness, o.language, o.p50_ms) for o in doc.overhead} == {
        ("slow", "en", 40.0),
        ("slow", "ar", 40.0),
    }
    report = render_markdown(doc)
    assert "| slow | en |" in report
    assert "+40.0" in report


async def test_without_a_meter_no_resources_are_reported() -> None:
    doc = await run_bench(_plan(), META, wer=[])
    assert all(g.resources is None for g in doc.groups)
    assert all(s.cpu_ms is None and s.peak_rss_mb is None for s in doc.samples)
    assert "CPU and memory" not in render_markdown(doc)


async def test_cpu_and_peak_memory_per_turn_and_per_group() -> None:
    doc = await run_bench(_plan(StepMeter()), META, wer=[])
    # Readings are taken right before and right after each measured turn, never in warm-up.
    assert {s.cpu_ms for s in doc.samples} == {2.0}
    assert [s.peak_rss_mb for s in doc.samples[:4]] == [102.0, 104.0, 106.0, 108.0]
    first = doc.groups[0].resources
    assert first is not None
    assert (first.cpu_ms.n, first.cpu_ms.p50_ms, first.cpu_ms.p95_ms) == (4, 2.0, 2.0)
    assert (first.peak_rss_mb, first.peak_rss_growth_mb) == (108.0, 7.0)
    last = doc.groups[-1].resources
    assert last is not None
    assert last.peak_rss_mb == 132.0
    report = render_markdown(doc)
    assert "## CPU and memory per turn" in report
    assert "| slow | ar | 2.0 | 2.0 | 132.0 | 7.0 |" in report


class EchoSTT:
    name = "echo"

    def __init__(self, answers: dict[str, str]) -> None:
        self.answers = answers

    async def transcribe(
        self, pcm: bytes, sample_rate: int, language: Language
    ) -> AsyncIterator[Transcript]:
        yield Transcript(self.answers[language.value], is_final=True)


async def test_measure_wer_per_language() -> None:
    corpus = [
        Utterance("en-0", Language.EN, "good morning to you", AudioClip.silence(20)),
        Utterance("ar-0", Language.AR, "صباح الخير", AudioClip.silence(20)),
    ]
    results = await measure_wer(
        EchoSTT({"en": "good morning to", "ar": "صباح الخير"}), corpus, LANGUAGES
    )
    assert {r.language: r.wer for r in results} == {"en": 0.25, "ar": 0.0}


def _sweep_plan(meter: StepMeter | None = None, levels: tuple[int, ...] = (1, 4)) -> BenchPlan:
    """Like `_plan`, but every session gets its own virtual clock, as `vbench run` does."""

    def session(first_token_ms: float, harness: str) -> RawPipeline:
        clock = VirtualClock()
        providers = Providers(
            stt=FakeSTT(clock),
            llm=FakeLLM(clock, first_token_ms=first_token_ms),
            tts=FakeTTS(clock),
        )
        return RawPipeline(providers, clock, harness=harness)

    corpus = [
        Utterance(f"{lang}-{i}", lang, "", AudioClip.silence(100))
        for lang in LANGUAGES
        for i in range(3)
    ]
    return BenchPlan(
        harnesses=[("raw", lambda: session(300, "raw")), ("slow", lambda: session(340, "slow"))],
        corpus=corpus,
        languages=LANGUAGES,
        runs=4,
        warmup=1,
        meter=meter,
        concurrency=levels,
    )


async def test_each_level_runs_its_sessions_and_reports_overhead_per_level() -> None:
    doc = await run_bench(_sweep_plan(levels=(4, 1)), META, wer=[])
    assert [(g.harness, g.concurrency, g.language) for g in doc.groups] == [
        ("raw", 1, "en"),
        ("raw", 1, "ar"),
        ("raw", 4, "en"),
        ("raw", 4, "ar"),
        ("slow", 1, "en"),
        ("slow", 1, "ar"),
        ("slow", 4, "en"),
        ("slow", 4, "ar"),
    ]
    assert [g.stages["first_audio"].n for g in doc.groups[:4]] == [4, 4, 16, 16]
    assert len(doc.samples) == 2 * 2 * (4 + 16)
    # Sessions start at different utterances, like independent calls.
    first_turns = [
        s.utterance_id
        for s in doc.samples
        if s.harness == "raw" and s.concurrency == 4 and s.run == 0 and s.language == "en"
    ]
    assert first_turns == ["en-0", "en-1", "en-2", "en-0"]
    assert {(o.harness, o.concurrency, o.p50_ms) for o in doc.overhead} == {
        ("slow", 1, 40.0),
        ("slow", 4, 40.0),
    }


async def test_resources_are_measured_only_without_overlapping_turns() -> None:
    doc = await run_bench(_sweep_plan(StepMeter()), META, wer=[])
    assert all((g.resources is None) == (g.concurrency > 1) for g in doc.groups)
    assert all((s.cpu_ms is None) == (s.concurrency > 1) for s in doc.samples)


async def test_sessions_of_a_level_overlap_in_real_time() -> None:
    """Four sessions of 30 ms turns take about as long as one, not four times as long."""
    clock = MonotonicClock()
    providers = Providers(
        stt=FakeSTT(clock, 5, 10), llm=FakeLLM(clock, 10, 0), tts=FakeTTS(clock, 10, 0)
    )
    plan = BenchPlan(
        harnesses=[("raw", lambda: RawPipeline(providers, clock, barge_in_after_ms=0))],
        corpus=[Utterance("en-0", Language.EN, "", AudioClip.silence(20))],
        languages=[Language.EN],
        runs=3,
        warmup=0,
        concurrency=(4,),
    )
    start = time.perf_counter()
    doc = await run_bench(plan, META, wer=[])
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert doc.groups[0].stages["first_audio"].n == 12
    serial_ms = 12 * doc.groups[0].stages["first_audio"].p50_ms
    assert elapsed_ms < serial_ms * 0.75


def test_report_tables_show_the_lowest_level_and_the_sweep_shows_all() -> None:
    doc = asyncio.run(run_bench(_sweep_plan(levels=(4, 16)), META, wer=[]))
    report = render_markdown(doc)
    assert "Tables up to the concurrency sweep are at 4 concurrent sessions" in report
    stage_table = report.split("## Time to stop audio")[0]
    assert stage_table.count("| raw | en |") == 1
    sweep = report.split("## Concurrency sweep")[1]
    assert "| raw | en | 4 | 16 |" in sweep
    assert "| slow | ar | 16 | 64 |" in sweep
    assert "| +40.0 | +40.0 |" in sweep
