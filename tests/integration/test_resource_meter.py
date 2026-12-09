import sys

import pytest

from vbench.adapters.resources import RusageMeter
from vbench.domain.resources import cpu_ms_between, peak_rss_growth_mb

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="getrusage is Unix only")


def _burn_cpu(ms: float) -> None:
    meter = RusageMeter()
    start = meter.sample()
    while cpu_ms_between(start, meter.sample()) < ms:
        sum(i * i for i in range(1_000))


def test_cpu_time_of_a_busy_loop_is_counted() -> None:
    meter = RusageMeter()
    before = meter.sample()
    _burn_cpu(30)
    after = meter.sample()
    assert cpu_ms_between(before, after) >= 30


def test_touching_new_memory_raises_the_high_water_mark() -> None:
    meter = RusageMeter()
    before = meter.sample()
    # Bigger than the whole peak so far, so the mark rises by 64 MiB whatever is resident now.
    # Fresh pages count towards RSS only once written, hence one write per page.
    block = bytearray(before.peak_rss_bytes + 64 * 1024 * 1024)
    for i in range(0, len(block), 4096):
        block[i] = 1
    after = meter.sample()
    del block
    assert after.peak_rss_mb > 0
    assert peak_rss_growth_mb(before, after) >= 64
