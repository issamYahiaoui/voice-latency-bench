"""Raw baseline: providers called directly with plain asyncio. No framework."""

from __future__ import annotations

from dataclasses import dataclass

from vbench.application.instrumented import InstrumentedTurn, Providers, turn_messages
from vbench.application.ports import Clock
from vbench.application.sentences import sentences
from vbench.domain.corpus import Utterance
from vbench.domain.timings import TurnTimings


@dataclass(slots=True)
class RawPipeline:
    providers: Providers
    clock: Clock
    harness: str = "raw"

    async def run(self, utterance: Utterance) -> TurnTimings:
        turn = InstrumentedTurn.begin(self.providers, self.clock)
        transcript = ""
        async for result in turn.stt.transcribe(
            utterance.audio.pcm, utterance.audio.sample_rate, utterance.language
        ):
            if result.is_final:
                transcript = result.text
        async for sentence in sentences(turn.llm.stream(turn_messages(transcript))):
            async for chunk in turn.tts.synthesize(sentence, utterance.language):
                if chunk:
                    turn.first_audio()
        return turn.recorder.timings()

    async def aclose(self) -> None:
        return None
