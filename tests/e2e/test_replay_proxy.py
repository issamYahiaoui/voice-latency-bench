"""A full `vbench run` against a real Tape proxy replaying `examples/tapes`.

Runs when TAPE_URL names a running proxy, as the Tape GitHub Action sets it in CI:

    tape serve --mode replay --tapes examples/tapes
    TAPE_URL=http://127.0.0.1:8787 uv run pytest tests/e2e/test_replay_proxy.py

With VBENCH_REQUIRE_TAPE=1 (set in CI) a missing proxy fails the test instead of skipping it.
"""

import json
import os
import urllib.request
from pathlib import Path
from typing import Any, cast

import pytest
from typer.testing import CliRunner

from vbench.cli import app

TAPE_URL = os.environ.get("TAPE_URL", "").rstrip("/")
TAPES = Path(__file__).parents[2] / "examples" / "tapes"

CONFIG = """
runs: 3
warmup: 1
clock: monotonic
harnesses: [raw, pipecat, livekit]
languages: [en, ar]
providers: {{kind: replay, llm_base_url: "{url}/v1"}}
corpus: {{kind: synthetic, per_language: 2}}
"""


@pytest.fixture
def tape_url() -> str:
    if TAPE_URL:
        return TAPE_URL
    if os.environ.get("VBENCH_REQUIRE_TAPE") == "1":
        pytest.fail("VBENCH_REQUIRE_TAPE=1 but TAPE_URL is not set")
    pytest.skip("set TAPE_URL to a Tape proxy replaying examples/tapes")


def _report(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(f"{url}/__tape/report", timeout=5) as response:
        return cast(dict[str, Any], json.load(response))


def test_run_replays_the_tape_through_every_harness(tape_url: str, tmp_path: Path) -> None:
    before = _report(tape_url)
    config = tmp_path / "replay.yaml"
    config.write_text(CONFIG.format(url=tape_url))
    out = tmp_path / "replay.json"

    result = CliRunner().invoke(app, ["run", "--config", str(config), "--output", str(out)])

    assert result.exit_code == 0, result.output
    doc = json.loads(out.read_text())
    assert doc["meta"]["providers"]["llm"] == "replayed-llm"
    assert {(g["harness"], g["language"]) for g in doc["groups"]} == {
        (h, lang) for h in ("raw", "pipecat", "livekit") for lang in ("en", "ar")
    }
    after = _report(tape_url)
    assert after["missing"] == before["missing"], "a request matched no tape"
    (name,) = (p.stem for p in TAPES.glob("*.json"))
    # Three harnesses and two languages, each with one warm-up turn and three measured turns.
    calls = after["used"].get(name, 0) - before["used"].get(name, 0)
    assert calls == 3 * 2 * (1 + 3)
