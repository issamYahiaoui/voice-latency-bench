import pytest

from vbench.adapters.resources import maxrss_to_bytes
from vbench.domain.resources import ResourceUsage, cpu_ms_between, peak_rss_growth_mb

MIB = 1024 * 1024


def test_cpu_between_two_readings_in_ms() -> None:
    before = ResourceUsage(cpu_ns=1_000_000, peak_rss_bytes=10 * MIB)
    after = ResourceUsage(cpu_ns=3_500_000, peak_rss_bytes=10 * MIB)
    assert cpu_ms_between(before, after) == 2.5


def test_peak_rss_in_mib_and_its_growth() -> None:
    before = ResourceUsage(cpu_ns=0, peak_rss_bytes=100 * MIB)
    after = ResourceUsage(cpu_ns=0, peak_rss_bytes=112 * MIB)
    assert after.peak_rss_mb == 112
    assert peak_rss_growth_mb(before, after) == 12


def test_readings_out_of_order_are_rejected() -> None:
    early = ResourceUsage(cpu_ns=1, peak_rss_bytes=1)
    late = ResourceUsage(cpu_ns=2, peak_rss_bytes=2)
    with pytest.raises(ValueError, match="CPU time went backwards"):
        cpu_ms_between(late, early)
    with pytest.raises(ValueError, match="peak RSS went down"):
        peak_rss_growth_mb(late, early)


@pytest.mark.parametrize(
    ("platform", "expected"), [("linux", 2048 * 1024), ("darwin", 2048), ("freebsd14", 2048 * 1024)]
)
def test_maxrss_units_per_platform(platform: str, expected: int) -> None:
    assert maxrss_to_bytes(2048, platform) == expected
