"""Harness overhead: how much later a harness delivers first audio than the raw baseline."""

from __future__ import annotations

from dataclasses import dataclass

from vbench.domain.stats import Summary

BASELINE_HARNESS = "raw"


@dataclass(frozen=True, slots=True)
class Overhead:
    harness: str
    language: str
    p50_ms: float
    p95_ms: float


def overhead_against_baseline(
    first_audio: dict[tuple[str, str], Summary],
) -> list[Overhead]:
    """Difference of p50 and p95 time to first audio, per harness and language, against raw."""
    result: list[Overhead] = []
    for (harness, language), summary in sorted(first_audio.items()):
        baseline = first_audio.get((BASELINE_HARNESS, language))
        if baseline is None or harness == BASELINE_HARNESS:
            continue
        result.append(
            Overhead(
                harness=harness,
                language=language,
                p50_ms=summary.p50 - baseline.p50,
                p95_ms=summary.p95 - baseline.p95,
            )
        )
    return result
