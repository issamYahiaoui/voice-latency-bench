"""Versioned results document (schema_version 2), the boundary between `run` and `report`."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

SCHEMA_VERSION = "2"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StageStats(_Model):
    n: int
    p50_ms: float
    p95_ms: float
    mean_ms: float


class TurnSample(_Model):
    harness: str
    language: str
    utterance_id: str
    run: int
    stt_first_partial_ms: float
    stt_final_ms: float
    llm_request_ms: float
    llm_first_token_ms: float
    tts_request_ms: float
    tts_first_byte_ms: float
    first_audio_ms: float
    barge_in_ms: float
    stop_audio_ms: float
    # Absent or null when the run did not measure resources (virtual clock, or no getrusage).
    cpu_ms: float | None = None
    peak_rss_mb: float | None = None


class ResourceStats(_Model):
    """CPU time per turn, and the process memory high-water mark, for one group."""

    cpu_ms: StageStats
    peak_rss_mb: float
    peak_rss_growth_mb: float


class GroupResult(_Model):
    harness: str
    language: str
    stages: dict[str, StageStats]
    glue: StageStats
    stop: StageStats
    resources: ResourceStats | None = None


class OverheadResult(_Model):
    harness: str
    language: str
    p50_ms: float
    p95_ms: float


class WerResult(_Model):
    stt: str
    language: str
    wer: float
    utterances: int


class RunMeta(_Model):
    created_at: str
    commit: str
    machine: str
    python: str
    clock: str
    stt_mode: Literal["batch", "streaming"] = "batch"
    barge_in_after_ms: float
    resources: Literal["getrusage", "off"] = "off"
    runs: int
    warmup: int
    providers: dict[str, str]


class ResultsDocument(_Model):
    schema_version: str = SCHEMA_VERSION
    meta: RunMeta
    groups: list[GroupResult]
    overhead: list[OverheadResult]
    wer: list[WerResult]
    samples: list[TurnSample]
