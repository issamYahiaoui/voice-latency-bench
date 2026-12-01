import pytest

from vbench.domain.overhead import overhead_against_baseline
from vbench.domain.stats import Summary, percentile


def test_percentile_matches_linear_interpolation() -> None:
    values = [float(v) for v in range(1, 101)]
    assert percentile(values, 50) == pytest.approx(50.5)
    assert percentile(values, 95) == pytest.approx(95.05)
    assert percentile([3.0], 95) == 3.0


@pytest.mark.parametrize("q", [-1, 101])
def test_percentile_rejects_out_of_range(q: float) -> None:
    with pytest.raises(ValueError, match="q must be"):
        percentile([1.0], q)


def test_percentile_rejects_empty() -> None:
    with pytest.raises(ValueError, match="empty"):
        percentile([], 50)


def test_overhead_is_difference_to_raw_per_language() -> None:
    first_audio = {
        ("raw", "en"): Summary(30, 700, 720, 705),
        ("pipecat", "en"): Summary(30, 740, 790, 745),
        ("pipecat", "ar"): Summary(30, 800, 850, 805),  # no raw baseline for ar
    }
    [only] = overhead_against_baseline(first_audio)
    assert (only.harness, only.language, only.p50_ms, only.p95_ms) == ("pipecat", "en", 40, 70)
