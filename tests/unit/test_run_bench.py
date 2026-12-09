from collections.abc import AsyncIterator

from vbench.adapters.clock import VirtualClock
from vbench.adapters.harnesses.raw import RawPipeline
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.application.ports import Transcript
from vbench.application.report import render_markdown
from vbench.application.results import RunMeta
from vbench.application.run_bench import BenchPlan, measure_wer, run_bench
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.resources import ResourceUsage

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
    corpus = [Utterance(f"{lang}-0", lang, "", AudioClip.silence(100)) for lang in Language]
    slow = Providers(stt=FakeSTT(clock), llm=FakeLLM(clock, first_token_ms=340), tts=FakeTTS(clock))
    return BenchPlan(
        harnesses=[
            ("raw", lambda: RawPipeline(providers, clock)),
            ("slow", lambda: RawPipeline(slow, clock, harness="slow")),
        ],
        corpus=corpus,
        languages=list(Language),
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
        EchoSTT({"en": "good morning to", "ar": "صباح الخير"}), corpus, list(Language)
    )
    assert {r.language: r.wer for r in results} == {"en": 0.25, "ar": 0.0}
