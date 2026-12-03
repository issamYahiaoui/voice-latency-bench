import json
from pathlib import Path

import pytest
import yaml

from vbench.config import FakeProviders
from vbench.playground import InvalidDelaysError, ProviderDelays, simulate_turn, simulate_turn_json

ROOT = Path(__file__).resolve().parents[2]


def test_defaults_match_the_benchmark_config() -> None:
    bench = yaml.safe_load((ROOT / "bench" / "overhead.yaml").read_text())
    fake = FakeProviders.model_validate(bench["providers"])
    defaults = ProviderDelays()
    for name in ProviderDelays.__dataclass_fields__:
        assert getattr(defaults, name) == getattr(fake, name)


async def test_benchmark_delays_give_exact_stage_times() -> None:
    timings = await simulate_turn(ProviderDelays())
    assert timings.stt_final_ms == 200
    assert timings.llm_first_token_ms == 500
    assert timings.tts_request_ms == 550  # five 10 ms tokens to finish the first sentence
    assert timings.first_audio_ms == 700


async def test_a_slower_llm_moves_first_audio_by_the_same_amount() -> None:
    base = await simulate_turn(ProviderDelays())
    slow = await simulate_turn(ProviderDelays(llm_first_token_ms=1300))
    assert slow.first_audio_ms - base.first_audio_ms == 1000
    assert slow.stt_final_ms == base.stt_final_ms


async def test_json_round_trip_is_deterministic() -> None:
    payload = json.dumps({"tts_first_byte_ms": 90, "llm_token_interval_ms": 0})
    first = json.loads(await simulate_turn_json(payload))
    assert first == json.loads(await simulate_turn_json(payload))
    assert first["ok"] is True
    assert first["timings"]["first_audio_ms"] == 590


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ('{"stt_first_partial_ms": 300}', "STT partial cannot arrive after the STT final"),
        ('{"llm_first_token_ms": -1}', "between 0 and"),
        ('{"llm_first_token_ms": 20000}', "between 0 and"),
        ('{"llm_first_token_ms": "fast"}', "must be a number"),
        ('{"llm_first_token_ms": true}', "must be a number"),
        ('{"temperature": 1}', "unknown delay"),
        ("[1, 2]", "JSON object"),
        ("not json", "Expecting value"),
    ],
)
async def test_invalid_input_returns_a_readable_error(payload: str, message: str) -> None:
    result = json.loads(await simulate_turn_json(payload))
    assert result["ok"] is False
    assert message in result["error"]


def test_invalid_delays_raise() -> None:
    with pytest.raises(InvalidDelaysError):
        ProviderDelays(stt_first_partial_ms=500, stt_final_ms=100)
