"""bench.yaml and environment settings, validated with Pydantic."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from vbench.domain.corpus import Language

HarnessName = Literal["raw", "pipecat", "livekit"]
SttMode = Literal["batch", "streaming"]
MAX_CONCURRENCY = 64


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class FakeProviders(_Strict):
    kind: Literal["fake"] = "fake"
    stt_first_partial_ms: float = Field(default=100, ge=0)
    stt_final_ms: float = Field(default=200, ge=0)
    llm_first_token_ms: float = Field(default=300, ge=0)
    llm_token_interval_ms: float = Field(default=10, ge=0)
    tts_first_byte_ms: float = Field(default=150, ge=0)
    tts_chunk_interval_ms: float = Field(default=20, ge=0)


class OpenAIProviders(_Strict):
    kind: Literal["openai"] = "openai"
    stt_model: str = "gpt-transcribe"
    llm_model: str = "gpt-5.4-mini"
    tts_model: str = "gpt-4o-mini-tts"
    tts_voice: str = "alloy"


class DeepgramCartesiaProviders(_Strict):
    """Deepgram STT, an OpenAI-compatible LLM and Cartesia TTS."""

    kind: Literal["deepgram-cartesia"] = "deepgram-cartesia"
    stt_model: str = "nova-3"
    llm_model: str = "gpt-5.4-mini"
    tts_model: str = "sonic-3.5"
    tts_voice_id: str | None = Field(
        default=None,
        description="Cartesia voice ID. Falls back to VBENCH_CARTESIA_VOICE_ID.",
    )


class ReplayProviders(_Strict):
    """Fake STT and TTS, and an OpenAI-compatible LLM behind a record and replay proxy.

    Point `llm_base_url` at a proxy such as Tape (llm-replay-proxy) serving recorded
    streams: the LLM stage then gets real-shaped chunks with no key and no tokens spent.
    """

    kind: Literal["replay"] = "replay"
    llm_base_url: HttpUrl = Field(
        default=HttpUrl("http://127.0.0.1:8787/v1"),
        description="OpenAI-compatible base URL of the replay proxy, including /v1.",
    )
    llm_model: str = "gpt-5.4-mini"
    stt_first_partial_ms: float = Field(default=100, ge=0)
    stt_final_ms: float = Field(default=200, ge=0)
    tts_first_byte_ms: float = Field(default=150, ge=0)
    tts_chunk_interval_ms: float = Field(default=20, ge=0)


class SyntheticCorpus(_Strict):
    """Silent clips of a fixed length; enough for fakes, which ignore the audio."""

    kind: Literal["synthetic"] = "synthetic"
    per_language: int = Field(default=20, ge=1)
    duration_ms: int = Field(default=2000, ge=20)


class FileCorpus(_Strict):
    kind: Literal["file"] = "file"
    path: Path = Path("corpus/utterances.json")


class BenchConfig(_Strict):
    runs: int = Field(default=30, ge=1, description="Measured turns per harness and language.")
    warmup: int = Field(default=3, ge=0, description="Unmeasured turns before measuring.")
    clock: Literal["monotonic", "virtual"] = "monotonic"
    stt_mode: SttMode = Field(
        default="batch",
        description="batch: STT gets the finished utterance. streaming: STT hears it in "
        "real time, 20 ms at a time, and stt_final is measured from end of speech.",
    )
    barge_in_after_ms: float = Field(
        default=100,
        ge=0,
        le=10_000,
        description="When the user talks over each reply, in ms after its first audio. "
        "stop_audio is measured from then.",
    )
    concurrency: list[Annotated[int, Field(ge=1, le=MAX_CONCURRENCY)]] = Field(
        default_factory=lambda: [1],
        min_length=1,
        description="Concurrent sessions per level. Each level runs this many sessions of a "
        "harness at once, each with its own pipeline, and reports p50 and p95 over all of them.",
    )
    languages: list[Language] = Field(default_factory=lambda: [Language.EN, Language.AR])
    harnesses: list[HarnessName] = Field(default_factory=lambda: ["raw", "pipecat", "livekit"])
    providers: Annotated[
        FakeProviders | OpenAIProviders | DeepgramCartesiaProviders | ReplayProviders,
        Field(discriminator="kind"),
    ] = FakeProviders()
    corpus: Annotated[SyntheticCorpus | FileCorpus, Field(discriminator="kind")] = SyntheticCorpus()
    output: Path = Path("results/latest.json")

    @model_validator(mode="after")
    def _concurrency_levels_are_distinct(self) -> BenchConfig:
        if len(set(self.concurrency)) != len(self.concurrency):
            raise ValueError(f"concurrency levels must be distinct, got {self.concurrency}")
        return self

    @model_validator(mode="after")
    def _streaming_needs_a_streaming_stt(self) -> BenchConfig:
        if self.stt_mode == "streaming" and not self.providers_have_fake_stt:
            raise ValueError(
                f"stt_mode streaming is not available for {self.providers.kind!r} providers: "
                "their STT takes a finished file"
            )
        return self

    @model_validator(mode="after")
    def _replay_needs_a_real_clock(self) -> BenchConfig:
        if self.providers.kind == "replay" and self.clock == "virtual":
            raise ValueError(
                "clock virtual is not available for replay providers: the proxy answers "
                "over HTTP in real time; use clock monotonic"
            )
        return self

    @property
    def providers_have_fake_stt(self) -> bool:
        """Fake STT ignores the audio, so there is no word error rate to measure."""
        return isinstance(self.providers, FakeProviders | ReplayProviders)

    @classmethod
    def load(cls, path: Path) -> BenchConfig:
        return cls.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})


class Settings(BaseSettings):
    """Secrets and endpoints from the environment. Never written to results or spans."""

    model_config = SettingsConfigDict(env_prefix="VBENCH_", env_file=".env", extra="ignore")

    openai_api_key: SecretStr | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    deepgram_api_key: SecretStr | None = None
    deepgram_base_url: str = "https://api.deepgram.com"
    cartesia_api_key: SecretStr | None = None
    cartesia_base_url: str = "https://api.cartesia.ai"
    cartesia_voice_id: str | None = None
    otel_enabled: bool = False
