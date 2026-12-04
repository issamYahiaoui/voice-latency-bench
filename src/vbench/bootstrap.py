"""Composition root: turn a validated config into providers, harnesses and a run plan."""

from __future__ import annotations

import os
import platform
import subprocess
from datetime import UTC, datetime

from vbench.adapters.clock import MonotonicClock, VirtualClock
from vbench.adapters.corpus_files import load_corpus, synthetic_corpus
from vbench.adapters.harnesses.registry import harness_factory
from vbench.adapters.providers.fake import FakeLLM, FakeStreamingSTT, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock
from vbench.application.results import RunMeta
from vbench.application.run_bench import BenchPlan
from vbench.config import BenchConfig, FakeProviders, OpenAIProviders, Settings
from vbench.domain.corpus import Utterance


class MissingCredentialsError(Exception):
    """A real provider was configured without its API key."""


def build_clock(config: BenchConfig) -> Clock:
    return VirtualClock() if config.clock == "virtual" else MonotonicClock()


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
            if settings.openai_api_key is None:
                raise MissingCredentialsError("set VBENCH_OPENAI_API_KEY to use openai providers")
            from openai import AsyncOpenAI

            from vbench.adapters.providers.openai_compat import OpenAILLM, OpenAISTT, OpenAITTS

            client = AsyncOpenAI(
                api_key=settings.openai_api_key.get_secret_value(),
                base_url=settings.openai_base_url,
            )
            return Providers(
                stt=OpenAISTT(client, real.stt_model),
                llm=OpenAILLM(client, real.llm_model),
                tts=OpenAITTS(client, real.tts_model, real.tts_voice),
            )


def build_corpus(config: BenchConfig) -> list[Utterance]:
    if config.corpus.kind == "file":
        return load_corpus(config.corpus.path)
    return synthetic_corpus(
        list(config.languages), config.corpus.per_language, config.corpus.duration_ms
    )


def build_plan(config: BenchConfig, providers: Providers, clock: Clock) -> BenchPlan:
    return BenchPlan(
        harnesses=[
            (h, harness_factory(h, providers, clock, config.barge_in_after_ms))
            for h in config.harnesses
        ],
        corpus=build_corpus(config),
        languages=list(config.languages),
        runs=config.runs,
        warmup=config.warmup,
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


def build_meta(config: BenchConfig, providers: Providers, deterministic: bool) -> RunMeta:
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
        runs=config.runs,
        warmup=config.warmup,
        providers={"stt": providers.stt.name, "llm": providers.llm.name, "tts": providers.tts.name},
    )
