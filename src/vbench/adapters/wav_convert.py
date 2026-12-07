"""Normalise WAV bytes to mono 16-bit PCM, the format the bench loads.

FLEURS ships IEEE float WAV (format tag 3), which the standard `wave` module cannot read, so
the RIFF chunks are parsed here. Conversion clips to [-1, 1] and rounds, so it is
deterministic and the converted file's SHA-256 is stable.
"""

from __future__ import annotations

import io
import struct
import sys
import wave
from array import array

PCM = 1
IEEE_FLOAT = 3
EXTENSIBLE = 0xFFFE


class WavFormatError(Exception):
    """The bytes are not a WAV this module can convert."""


def _chunks(data: bytes) -> dict[bytes, bytes]:
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise WavFormatError("not a RIFF/WAVE file")
    chunks: dict[bytes, bytes] = {}
    pos = 12
    while pos + 8 <= len(data):
        tag, size = data[pos : pos + 4], struct.unpack_from("<I", data, pos + 4)[0]
        chunks.setdefault(tag, data[pos + 8 : pos + 8 + size])
        pos += 8 + size + (size & 1)
    if b"fmt " not in chunks or b"data" not in chunks:
        raise WavFormatError("missing fmt or data chunk")
    return chunks


def _pcm16(samples: array[float] | array[int], scale: float) -> bytes:
    out = array("h", (round(max(-1.0, min(1.0, s / scale)) * 32767) for s in samples))
    if sys.byteorder == "big":
        out.byteswap()
    return out.tobytes()


def to_mono_pcm16(data: bytes) -> tuple[bytes, int]:
    """Return (little-endian 16-bit PCM, sample rate) for a mono WAV of any common format."""
    chunks = _chunks(data)
    tag, channels, rate = struct.unpack_from("<HHI", chunks[b"fmt "], 0)
    bits = struct.unpack_from("<H", chunks[b"fmt "], 14)[0]
    if tag == EXTENSIBLE:
        tag = struct.unpack_from("<H", chunks[b"fmt "], 24)[0]
    if channels != 1:
        raise WavFormatError(f"{channels} channels; expected mono")
    raw = chunks[b"data"]
    if tag == PCM and bits == 16:
        return raw[: len(raw) // 2 * 2], rate
    if tag == IEEE_FLOAT and bits in (32, 64):
        typecode = "f" if bits == 32 else "d"
        floats = array(typecode)
        floats.frombytes(raw[: len(raw) // floats.itemsize * floats.itemsize])
        if sys.byteorder == "big":
            floats.byteswap()
        return _pcm16(floats, 1.0), rate
    if tag == PCM and bits == 32:
        ints = array("i")
        ints.frombytes(raw[: len(raw) // 4 * 4])
        if sys.byteorder == "big":
            ints.byteswap()
        return _pcm16(ints, 2**31), rate
    raise WavFormatError(f"format tag {tag}, {bits}-bit is not supported")


def wav_bytes(pcm: bytes, sample_rate: int) -> bytes:
    """Mono 16-bit PCM in, the same audio as WAV bytes out."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sample_rate)
        out.writeframes(pcm)
    return buffer.getvalue()


def normalise_wav(data: bytes) -> bytes:
    """WAV bytes in, mono 16-bit PCM WAV bytes out."""
    return wav_bytes(*to_mono_pcm16(data))
