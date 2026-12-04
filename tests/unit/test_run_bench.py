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


def _plan() -> BenchPlan:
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
