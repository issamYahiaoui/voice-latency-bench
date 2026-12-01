"""Clock adapters: real monotonic time, and virtual time for deterministic fake runs."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass


class MonotonicClock:
    """`time.perf_counter_ns`: monotonic, highest available resolution."""

    def now_ns(self) -> int:
        return time.perf_counter_ns()

    async def sleep(self, seconds: float) -> None:
        await asyncio.sleep(seconds)


@dataclass(slots=True)
class VirtualClock:
    """Time advances only when a fake sleeps, so a run with fakes is reproducible exactly.

    Harness code costs zero virtual time, so this clock cannot measure overhead; it exists
    to check that the measurement and reporting path is deterministic.
    """

    _now_ns: int = 0

    def now_ns(self) -> int:
        return self._now_ns

    async def sleep(self, seconds: float) -> None:
        self._now_ns += round(seconds * 1_000_000_000)
        await asyncio.sleep(0)
