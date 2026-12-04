"""Harness registry: maps a harness name to its adapter, imported only when used."""

from __future__ import annotations

from collections.abc import Callable
from importlib import import_module

from vbench.application.barge_in import DEFAULT_AFTER_MS
from vbench.application.instrumented import Providers
from vbench.application.ports import Clock, VoicePipeline

_HARNESSES: dict[str, tuple[str, str, str]] = {
    "raw": ("vbench.adapters.harnesses.raw", "RawPipeline", ""),
    "pipecat": ("vbench.adapters.harnesses.pipecat", "PipecatPipeline", "pipecat"),
    "livekit": ("vbench.adapters.harnesses.livekit", "LiveKitPipeline", "livekit"),
}


class HarnessUnavailableError(Exception):
    """The harness's optional dependencies are not installed."""


def harness_factory(
    name: str, providers: Providers, clock: Clock, barge_in_after_ms: float = DEFAULT_AFTER_MS
) -> Callable[[], VoicePipeline]:
    module_name, class_name, extra = _HARNESSES[name]

    def build() -> VoicePipeline:
        try:
            module = import_module(module_name)
        except ImportError as error:
            hint = f"install it with `uv sync --extra {extra}`"
            raise HarnessUnavailableError(f"harness {name!r} unavailable: {hint}") from error
        pipeline: VoicePipeline = getattr(module, class_name)(
            providers=providers, clock=clock, barge_in_after_ms=barge_in_after_ms
        )
        return pipeline

    return build
