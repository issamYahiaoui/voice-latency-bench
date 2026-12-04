"""The user's side of an interruption: talking over the reply once it is audible."""

from __future__ import annotations

from vbench.application.instrumented import InstrumentedTurn
from vbench.application.ports import Clock

DEFAULT_AFTER_MS = 100.0


class ReplyEndedError(Exception):
    """The reply finished before the user talked over it, so there was nothing to stop."""

    def __init__(self, after_ms: float) -> None:
        super().__init__(
            f"the reply ended before the barge-in {after_ms:g} ms after first audio; "
            "lower barge_in_after_ms"
        )


async def talk_over(turn: InstrumentedTurn, clock: Clock, after_ms: float) -> None:
    """Return the moment the user starts talking, `after_ms` after the reply's first audio.

    The barge-in is marked here, so the caller's next step is the harness being told.
    """
    await turn.audio_started.wait()
    await clock.sleep(after_ms / 1000)
    turn.barge_in()
