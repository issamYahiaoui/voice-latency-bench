"""Process resource usage: CPU time and the resident-memory high-water mark."""

from __future__ import annotations

from dataclasses import dataclass

_BYTES_PER_MB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class ResourceUsage:
    """A reading of the whole process at one instant.

    `cpu_ns` is user plus system CPU time of every thread so far; it only grows.
    `peak_rss_bytes` is the most resident memory the process has held so far; it only grows.
    """

    cpu_ns: int
    peak_rss_bytes: int

    @property
    def peak_rss_mb(self) -> float:
        return self.peak_rss_bytes / _BYTES_PER_MB


def cpu_ms_between(before: ResourceUsage, after: ResourceUsage) -> float:
    """CPU time the process spent between two readings, in milliseconds."""
    if after.cpu_ns < before.cpu_ns:
        raise ValueError("CPU time went backwards: readings are out of order")
    return (after.cpu_ns - before.cpu_ns) / 1_000_000


def peak_rss_growth_mb(before: ResourceUsage, after: ResourceUsage) -> float:
    """How far the memory high-water mark rose between two readings, in MiB."""
    if after.peak_rss_bytes < before.peak_rss_bytes:
        raise ValueError("peak RSS went down: readings are out of order")
    return (after.peak_rss_bytes - before.peak_rss_bytes) / _BYTES_PER_MB
