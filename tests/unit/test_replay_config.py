import pytest
from pydantic import SecretStr, ValidationError

from vbench.adapters.clock import MonotonicClock
from vbench.bootstrap import REPLAY_PLACEHOLDER_KEY, build_providers
from vbench.config import BenchConfig, ReplayProviders, Settings

REPLAY = {"kind": "replay", "llm_base_url": "http://127.0.0.1:9999/v1"}


def test_replay_needs_the_monotonic_clock() -> None:
    with pytest.raises(ValidationError, match="clock virtual"):
        BenchConfig.model_validate({"clock": "virtual", "providers": REPLAY})


def test_replay_rejects_a_base_url_that_is_not_a_url() -> None:
    with pytest.raises(ValidationError, match="llm_base_url"):
        BenchConfig.model_validate({"providers": {"kind": "replay", "llm_base_url": "proxy"}})


def test_replay_has_fake_stt_so_streaming_works_and_wer_is_skipped() -> None:
    config = BenchConfig.model_validate({"stt_mode": "streaming", "providers": REPLAY})
    assert isinstance(config.providers, ReplayProviders)
    assert config.providers_have_fake_stt
    assert not BenchConfig.model_validate({"providers": {"kind": "openai"}}).providers_have_fake_stt


@pytest.mark.parametrize(
    ("mode", "stt"), [("batch", "fake-stt"), ("streaming", "fake-streaming-stt")]
)
def test_replay_sends_only_the_llm_to_the_proxy(mode: str, stt: str) -> None:
    config = BenchConfig.model_validate({"stt_mode": mode, "providers": REPLAY})
    providers = build_providers(config, Settings(openai_api_key=None), MonotonicClock())
    assert (providers.stt.name, providers.llm.name, providers.tts.name) == (
        stt,
        "replayed-llm",
        "fake-tts",
    )
    client = getattr(providers.llm, "client")  # noqa: B009  # OpenAILLM keeps its client here
    assert str(client.base_url) == "http://127.0.0.1:9999/v1/"
    assert client.api_key == REPLAY_PLACEHOLDER_KEY


def test_replay_passes_a_key_through_for_a_recording_proxy() -> None:
    config = BenchConfig.model_validate({"providers": REPLAY})
    settings = Settings(openai_api_key=SecretStr("sk-test"))
    providers = build_providers(config, settings, MonotonicClock())
    assert getattr(providers.llm, "client").api_key == "sk-test"  # noqa: B009
