"""Percentiles and per-stage summaries."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from vbench.domain.timings import Stage, TurnTimings


def percentile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile, q in [0, 100]. Same method as numpy's default."""
    if not values:
        raise ValueError("percentile of an empty sequence")
    if not 0 <= q <= 100:
        raise ValueError("q must be within [0, 100]")
    ordered = sorted(values)
    rank = (len(ordered) - 1) * q / 100
    low, high = math.floor(rank), math.ceil(rank)
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


@dataclass(frozen=True, slots=True)
class Summary:
    n: int
    p50: float
    p95: float
    mean: float

    @classmethod
    def of(cls, values: Sequence[float]) -> Summary:
        return cls(
            n=len(values),
            p50=percentile(values, 50),
            p95=percentile(values, 95),
            mean=sum(values) / len(values),
        )


REPORTED_STAGES: tuple[Stage, ...] = (
    Stage.STT_FIRST_PARTIAL,
    Stage.STT_FINAL,
    Stage.LLM_FIRST_TOKEN,
    Stage.TTS_FIRST_BYTE,
    Stage.FIRST_AUDIO,
)


def summarize_stages(turns: Sequence[TurnTimings]) -> dict[Stage, Summary]:
    return {s: Summary.of([t.stage_ms(s) for t in turns]) for s in REPORTED_STAGES}


def summarize_glue(turns: Sequence[TurnTimings]) -> Summary:
    return Summary.of([t.glue_ms for t in turns])


def summarize_stop(turns: Sequence[TurnTimings]) -> Summary:
    """Time to stop the reply's audio after the user talks over it."""
    return Summary.of([t.stop_ms for t in turns])
