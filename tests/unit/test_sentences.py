from collections.abc import AsyncIterator

from vbench.application.sentences import sentences


async def _deltas(*parts: str) -> AsyncIterator[str]:
    for part in parts:
        yield part


async def test_splits_on_sentence_end_including_arabic_question_mark() -> None:
    got = [s async for s in sentences(_deltas("Hi there", ". How", " are you? ", "كيف؟ ", "bye"))]
    assert got == ["Hi there.", "How are you?", "كيف؟", "bye"]
