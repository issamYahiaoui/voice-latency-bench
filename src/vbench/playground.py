"""One turn of the raw baseline against fake providers on virtual time.

This is the entry point of the browser playground, which loads the `vbench` wheel into
Pyodide and calls `simulate_turn_json`. It imports only the standard library and
`opentelemetry-api`, so it runs anywhere CPython does, WebAssembly included.

On the virtual clock harness code costs nothing, so the timings are exactly what the fake
providers' delays add up to through the real raw pipeline: sentence splitting, TTS start,
first audio. Harness overhead is measured separately, on the monotonic clock, by `make bench`.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from typing import cast

from vbench.adapters.clock import VirtualClock
from vbench.adapters.harnesses.raw import RawPipeline
from vbench.adapters.providers.fake import FakeLLM, FakeSTT, FakeTTS
from vbench.application.instrumented import Providers
from vbench.domain.corpus import AudioClip, Language, Utterance
from vbench.domain.timings import TurnTimings

MAX_DELAY_MS = 10_000


class InvalidDelaysError(ValueError):
    """Provider delays that no provider could produce."""


@dataclass(frozen=True, slots=True)
class ProviderDelays:
    """Fake provider delays in milliseconds. Defaults match `bench/overhead.yaml`."""

    stt_first_partial_ms: float = 100
    stt_final_ms: float = 200
    llm_first_token_ms: float = 300
    llm_token_interval_ms: float = 10
    tts_first_byte_ms: float = 150

    def __post_init__(self) -> None:
        for f in fields(self):
            value: float = getattr(self, f.name)
            if not 0 <= value <= MAX_DELAY_MS:
                raise InvalidDelaysError(f"{f.name} must be between 0 and {MAX_DELAY_MS} ms")
        if self.stt_first_partial_ms > self.stt_final_ms:
            raise InvalidDelaysError("the STT partial cannot arrive after the STT final")


def _numbers(value: object) -> dict[str, float]:
    if not isinstance(value, dict):
        raise InvalidDelaysError("delays must be a JSON object")
    result: dict[str, float] = {}
    known = {f.name for f in fields(ProviderDelays)}
    for key, item in cast(dict[str, object], value).items():
        if key not in known:
            raise InvalidDelaysError(f"unknown delay {key!r}; expected one of {sorted(known)}")
        if isinstance(item, bool) or not isinstance(item, int | float):
            raise InvalidDelaysError(f"{key} must be a number")
        result[key] = float(item)
    return result


_UTTERANCE = Utterance("playground", Language.EN, "", AudioClip.silence(20))


async def simulate_turn(delays: ProviderDelays) -> TurnTimings:
    """Run one turn of the raw pipeline with fakes that wait exactly `delays`."""
    clock = VirtualClock()
    providers = Providers(
        stt=FakeSTT(clock, delays.stt_first_partial_ms, delays.stt_final_ms),
        llm=FakeLLM(clock, delays.llm_first_token_ms, delays.llm_token_interval_ms),
        tts=FakeTTS(clock, delays.tts_first_byte_ms),
    )
    return await RawPipeline(providers, clock).run(_UTTERANCE)


async def simulate_turn_json(delays_json: str) -> str:
    """JSON in, JSON out: `{"ok": true, "timings": {...}}` or `{"ok": false, "error": "..."}`."""
    try:
        delays = ProviderDelays(**_numbers(json.loads(delays_json)))
    except (TypeError, ValueError) as error:
        return json.dumps({"ok": False, "error": str(error)})
    timings = await simulate_turn(delays)
    return json.dumps({"ok": True, "timings": asdict(timings)})
