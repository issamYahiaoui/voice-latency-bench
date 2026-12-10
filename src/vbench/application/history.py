"""Results history: one summary per release, so the page can show time to first audio over time.

`results/latest.json` is overwritten on every release. Each release also appends a compact
summary of it to `results/history.json`: time to first audio and harness overhead per harness and
language, with the commit, date and providers that produced them.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field

from vbench.application.results import ResultsDocument, base_concurrency

HISTORY_SCHEMA_VERSION = "1"
FIRST_AUDIO = "first_audio"

_VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


class InvalidVersionError(ValueError):
    """A release version that is not `MAJOR.MINOR.PATCH` (an optional leading `v` is allowed)."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HarnessPoint(_Model):
    harness: str
    language: str
    first_audio_p50_ms: float
    first_audio_p95_ms: float
    # None for the raw baseline, which overhead is measured against.
    overhead_p50_ms: float | None = None
    overhead_p95_ms: float | None = None


class ReleaseSummary(_Model):
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    commit: str
    created_at: str
    runs: int
    stt_mode: str
    providers: dict[str, str]
    points: list[HarnessPoint]


class HistoryDocument(_Model):
    schema_version: str = HISTORY_SCHEMA_VERSION
    releases: list[ReleaseSummary] = []


def normalize_version(version: str) -> str:
    """`v0.7.0` and `0.7.0` both become `0.7.0`; anything else raises InvalidVersionError."""
    match = _VERSION.match(version.strip())
    if not match:
        raise InvalidVersionError(f"not a release version: {version!r} (expected 1.2.3)")
    return ".".join(match.groups())


def _version_key(version: str) -> tuple[int, int, int]:
    major, minor, patch = (int(part) for part in normalize_version(version).split("."))
    return major, minor, patch


def summarize(doc: ResultsDocument, version: str) -> ReleaseSummary:
    """The part of a results document the history keeps, for one release.

    Only the lowest concurrency level is kept, so releases stay comparable when the sweep changes.
    """
    level = base_concurrency(doc)
    overhead = {(o.harness, o.language): o for o in doc.overhead if o.concurrency == level}
    points: list[HarnessPoint] = []
    for group in (g for g in doc.groups if g.concurrency == level):
        stats = group.stages.get(FIRST_AUDIO)
        if stats is None:
            continue
        extra = overhead.get((group.harness, group.language))
        points.append(
            HarnessPoint(
                harness=group.harness,
                language=group.language,
                first_audio_p50_ms=stats.p50_ms,
                first_audio_p95_ms=stats.p95_ms,
                overhead_p50_ms=extra.p50_ms if extra else None,
                overhead_p95_ms=extra.p95_ms if extra else None,
            )
        )
    meta = doc.meta
    return ReleaseSummary(
        version=normalize_version(version),
        commit=meta.commit,
        created_at=meta.created_at,
        runs=meta.runs,
        stt_mode=meta.stt_mode,
        providers=dict(meta.providers),
        points=points,
    )


def append_release(history: HistoryDocument, summary: ReleaseSummary) -> HistoryDocument:
    """Add a release, replacing an earlier entry for the same version; oldest release first."""
    kept = [r for r in history.releases if r.version != summary.version]
    releases = sorted([*kept, summary], key=lambda r: _version_key(r.version))
    return HistoryDocument(schema_version=HISTORY_SCHEMA_VERSION, releases=releases)
