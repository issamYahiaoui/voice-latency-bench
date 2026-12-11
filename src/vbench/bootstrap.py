"""Composition root: turn a validated config into providers, harnesses and a run plan."""

from __future__ import annotations

import os
import platform
import subprocess
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import SecretStr

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.corpus_files import load_corpus, synthetic_corpus
from vbench.adapters.harnesses.registry import harness_factory
from vbench.adapters.providers.fake import FakeLLM, FakeStreamingSTT, FakeSTT, FakeTTS
from vbench.adapters.resources import rusage_meter_or_none
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock, LanguageModel, ResourceMeter, VoicePipeline
from vbench.application.results import RunMeta
from vbench.application.run_bench import BenchPlan, PipelineFactory
from vbench.config import (
    BenchConfig,
    DeepgramCartesiaProviders,
    FakeProviders,
    OpenAIProviders,
    ReplayProviders,
    Settings,
)
from vbench.domain.corpus import Utterance

if TYPE_CHECKING:
    from openai import AsyncOpenAI


class MissingCredentialsError(Exception):
    """A real provider was configured without its API key."""


def build_clock(config: BenchConfig) -> Clock:
    return VirtualClock() if config.clock == "virtual" else MonotonicClock()


def build_meter(config: BenchConfig) -> ResourceMeter | None:
    """CPU and memory readings vary from run to run, so a virtual-clock run takes none."""
    return None if config.clock == "virtual" else rusage_meter_or_none()


def build_providers(config: BenchConfig, settings: Settings, clock: Clock) -> Providers:
    match config.providers:
        case FakeProviders() as fake:
            streaming = config.stt_mode == "streaming"
            stt_type = FakeStreamingSTT if streaming else FakeSTT
            return Providers(
                stt=stt_type(clock, fake.stt_first_partial_ms, fake.stt_final_ms),
                llm=FakeLLM(clock, fake.llm_first_token_ms, fake.llm_token_interval_ms),
                tts=FakeTTS(clock, fake.tts_first_byte_ms, fake.tts_chunk_interval_ms),
            )
        case OpenAIProviders() as real:
            from vbench.adapters.providers.openai_compat import OpenAILLM, OpenAISTT, OpenAITTS

            client = _openai_client(settings)
            return Providers(
                stt=OpenAISTT(client, real.stt_model),
                llm=OpenAILLM(client, real.llm_model),
                tts=OpenAITTS(client, real.tts_model, real.tts_voice),
            )
        case DeepgramCartesiaProviders() as real:
            return _deepgram_cartesia(real, settings)
        case ReplayProviders() as replay:
            return _replay(replay, settings, clock, config.stt_mode == "streaming")


def _require(secret: SecretStr | None, variable: str, kind: str) -> str:
    if secret is None:
        raise MissingCredentialsError(f"set {variable} to use {kind} providers")
    return secret.get_secret_value()


def _openai_client(settings: Settings) -> AsyncOpenAI:
    api_key = _require(settings.openai_api_key, "VBENCH_OPENAI_API_KEY", "openai")
    from openai import AsyncOpenAI

    return AsyncOpenAI(api_key=api_key, base_url=settings.openai_base_url)


def _openai_llm(settings: Settings, model: str) -> LanguageModel:
    from vbench.adapters.providers.openai_compat import OpenAILLM

    return OpenAILLM(_openai_client(settings), model)


REPLAY_PLACEHOLDER_KEY = "replay-needs-no-key"


def _replay(
    replay: ReplayProviders, settings: Settings, clock: Clock, streaming: bool
) -> Providers:
    """A replaying proxy needs no key. One that records forwards the key it is sent,
    so VBENCH_OPENAI_API_KEY is passed through when set."""
    from openai import AsyncOpenAI

    from vbench.adapters.providers.openai_compat import OpenAILLM

    key = settings.openai_api_key
    client = AsyncOpenAI(
        api_key=key.get_secret_value() if key else REPLAY_PLACEHOLDER_KEY,
        base_url=str(replay.llm_base_url),
    )
    return Providers(
        stt=(FakeStreamingSTT if streaming else FakeSTT)(
            clock, replay.stt_first_partial_ms, replay.stt_final_ms
        ),
        llm=OpenAILLM(client, replay.llm_model, name="replayed-llm"),
        tts=FakeTTS(clock, replay.tts_first_byte_ms, replay.tts_chunk_interval_ms),
    )


def _deepgram_cartesia(real: DeepgramCartesiaProviders, settings: Settings) -> Providers:
    kind = "deepgram-cartesia"
    deepgram_key = _require(settings.deepgram_api_key, "VBENCH_DEEPGRAM_API_KEY", kind)
    cartesia_key = _require(settings.cartesia_api_key, "VBENCH_CARTESIA_API_KEY", kind)
    voice_id = real.tts_voice_id or settings.cartesia_voice_id
    if not voice_id:
        raise MissingCredentialsError(
            f"set VBENCH_CARTESIA_VOICE_ID or providers.tts_voice_id to use {kind} providers"
        )
    from vbench.adapters.providers.cartesia import CartesiaTTS, cartesia_client
    from vbench.adapters.providers.deepgram import DeepgramSTT, deepgram_client

    return Providers(
        stt=DeepgramSTT(deepgram_client(deepgram_key, settings.deepgram_base_url), real.stt_model),
        llm=_openai_llm(settings, real.llm_model),
        tts=CartesiaTTS(
            cartesia_client(cartesia_key, settings.cartesia_base_url), real.tts_model, voice_id
        ),
    )


def build_corpus(config: BenchConfig) -> list[Utterance]:
    if config.corpus.kind == "file":
        return load_corpus(config.corpus.path)
    return synthetic_corpus(
        list(config.languages), config.corpus.per_language, config.corpus.duration_ms
    )


def _session_factory(
    config: BenchConfig, name: str, providers: Providers, clock: Clock, settings: Settings
) -> PipelineFactory:
    """Builds one session of a harness.

    Real time is shared by every session, so sessions share the providers. Virtual time
    advances by each sleep, so concurrent sessions on one virtual clock would add up their
    waits; each gets its own clock and fakes instead.
    """
    if not isinstance(clock, VirtualClock):
        return harness_factory(name, providers, clock, config.barge_in_after_ms)

    def build() -> VoicePipeline:
        own_clock = VirtualClock()
        own = build_providers(config, settings, own_clock)
        return harness_factory(name, own, own_clock, config.barge_in_after_ms)()

    return build


def build_plan(
    config: BenchConfig,
    providers: Providers,
    clock: Clock,
    meter: ResourceMeter | None = None,
    settings: Settings | None = None,
) -> BenchPlan:
    settings = settings or Settings()
    return BenchPlan(
        harnesses=[
            (h, _session_factory(config, h, providers, clock, settings)) for h in config.harnesses
        ],
        corpus=build_corpus(config),
        languages=list(config.languages),
        runs=config.runs,
        warmup=config.warmup,
        meter=meter,
        concurrency=sorted(config.concurrency),
    )


def _commit() -> str:
    if sha := os.environ.get("GITHUB_SHA"):
        return sha[:7]
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return out.stdout.strip()


def build_meta(
    config: BenchConfig,
    providers: Providers,
    deterministic: bool,
    meter: ResourceMeter | None = None,
) -> RunMeta:
    """Run metadata. `deterministic` pins the fields that vary between machines and runs."""
    return RunMeta(
        created_at="1970-01-01T00:00:00Z" if deterministic else datetime.now(UTC).isoformat(),
        commit="deterministic" if deterministic else _commit(),
        machine="deterministic"
        if deterministic
        else f"{platform.system()} {platform.machine()}, {os.cpu_count()} CPUs",
        python=platform.python_version() if not deterministic else "deterministic",
        clock=config.clock,
        stt_mode=config.stt_mode,
        barge_in_after_ms=config.barge_in_after_ms,
        resources="getrusage" if meter else "off",
        runs=config.runs,
        warmup=config.warmup,
        concurrency=sorted(config.concurrency),
        providers={"stt": providers.stt.name, "llm": providers.llm.name, "tts": providers.tts.name},
    )
