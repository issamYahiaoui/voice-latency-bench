"""Raw baseline: providers called directly with plain asyncio. No framework.

With no SDK to emit telemetry, this adapter writes its own GenAI spans (no-ops unless
telemetry is configured): `invoke_agent raw` per turn and `chat {model}` per LLM call.
Span attributes carry names and timings only, never prompts or completions.
"""

from __future__ import annotations

from dataclasses import dataclass

from opentelemetry import trace

from vbench.application.instrumented import InstrumentedTurn, Providers, turn_messages
from vbench.application.ports import Clock
from vbench.application.sentences import sentences
from vbench.application.speech import speak
from vbench.domain.corpus import Utterance
from vbench.domain.timings import TurnTimings

_tracer = trace.get_tracer("vbench.raw")


@dataclass(slots=True)
class RawPipeline:
    providers: Providers
    clock: Clock
    harness: str = "raw"

    async def run(self, utterance: Utterance) -> TurnTimings:
        with _tracer.start_as_current_span(
            "invoke_agent raw",
            attributes={"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": "raw"},
        ):
            turn, transcript = await self._listen(utterance)
            model = turn.llm.name
            with _tracer.start_as_current_span(
                f"chat {model}",
                attributes={"gen_ai.operation.name": "chat", "gen_ai.request.model": model},
            ):
                async for sentence in sentences(turn.llm.stream(turn_messages(transcript))):
                    async for chunk in turn.tts.synthesize(sentence, utterance.language):
                        if chunk:
                            turn.first_audio()
            return turn.recorder.timings()

    async def _listen(self, utterance: Utterance) -> tuple[InstrumentedTurn, str]:
        """Transcribe the user's turn; the turn's clock starts when they stop speaking."""
        clip, language = utterance.audio, utterance.language
        if self.providers.streaming_stt:
            turn = InstrumentedTurn.open(self.providers, self.clock)
            audio = speak(clip, self.clock, turn.end_of_speech)
            results = turn.streaming_stt.transcribe_stream(audio, clip.sample_rate, language)
        else:
            turn = InstrumentedTurn.begin(self.providers, self.clock)
            results = turn.stt.transcribe(clip.pcm, clip.sample_rate, language)
        transcript = ""
        async for result in results:
            if result.is_final:
                transcript = result.text
        return turn, transcript

    async def aclose(self) -> None:
        return None
