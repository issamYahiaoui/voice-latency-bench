import io
import struct
import wave
from array import array

import pytest

from vbench.adapters.wav_convert import WavFormatError, normalise_wav, to_mono_pcm16


def _riff(tag: int, channels: int, bits: int, payload: bytes, rate: int = 16_000) -> bytes:
    block = channels * bits // 8
    fmt = struct.pack("<HHIIHH", tag, channels, rate, rate * block, block, bits)
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt
    body += b"data" + struct.pack("<I", len(payload)) + payload
    return b"RIFF" + struct.pack("<I", len(body)) + body


def test_float32_is_clipped_and_scaled_to_pcm16() -> None:
    floats = array("f", [0.0, 0.5, -1.0, 1.5])
    pcm, rate = to_mono_pcm16(_riff(3, 1, 32, floats.tobytes()))
    assert rate == 16_000
    assert list(array("h", pcm)) == [0, 16384, -32767, 32767]


def test_pcm16_passes_through_and_normalised_file_loads() -> None:
    samples = array("h", [1, -2, 3])
    out = normalise_wav(_riff(1, 1, 16, samples.tobytes(), rate=8_000))
    with wave.open(io.BytesIO(out), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 8_000)
        assert list(array("h", wav.readframes(3))) == [1, -2, 3]


def test_conversion_is_deterministic() -> None:
    data = _riff(3, 1, 32, array("f", [0.1, -0.3, 0.7]).tobytes())
    assert normalise_wav(data) == normalise_wav(data)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"not a wav", "RIFF"),
        (_riff(1, 2, 16, b"\x00" * 8), "channels"),
        (_riff(6, 1, 8, b"\x00" * 4), "not supported"),
    ],
)
def test_unsupported_input_is_rejected(data: bytes, message: str) -> None:
    with pytest.raises(WavFormatError, match=message):
        to_mono_pcm16(data)
