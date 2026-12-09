"""Resource meter on `resource.getrusage`, for Unix (Linux and macOS)."""

from __future__ import annotations

import sys
from types import ModuleType

from vbench.domain.resources import ResourceUsage

_NS_PER_S = 1_000_000_000


def _resource_module() -> ModuleType | None:
    try:
        import resource
    except ImportError:  # Windows and WebAssembly builds of Python have no `resource`.
        return None
    return resource


def maxrss_to_bytes(ru_maxrss: int, platform: str = sys.platform) -> int:
    """`ru_maxrss` is in kibibytes on Linux and the BSDs, but in bytes on macOS."""
    return ru_maxrss if platform == "darwin" else ru_maxrss * 1024


class RusageMeter:
    """Reads `getrusage(RUSAGE_SELF)`: every thread of this process, children excluded.

    Each harness runs its turns in this process, one turn at a time, so the CPU time
    between two readings around a turn is that turn's, including any threads the harness
    starts. The memory figure is the process high-water mark, which never falls.
    """

    name = "getrusage"

    def __init__(self) -> None:
        module = _resource_module()
        if module is None:
            raise ResourceMeterUnavailableError("the resource module is not available here")
        self._resource = module

    def sample(self) -> ResourceUsage:
        usage = self._resource.getrusage(self._resource.RUSAGE_SELF)
        cpu_s: float = usage.ru_utime + usage.ru_stime
        return ResourceUsage(
            cpu_ns=round(cpu_s * _NS_PER_S), peak_rss_bytes=maxrss_to_bytes(usage.ru_maxrss)
        )


class ResourceMeterUnavailableError(Exception):
    """This platform cannot report process CPU time and peak memory."""


def rusage_meter_or_none() -> RusageMeter | None:
    try:
        return RusageMeter()
    except ResourceMeterUnavailableError:
        return None
