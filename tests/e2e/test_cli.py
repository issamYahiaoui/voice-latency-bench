import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from vbench.cli import app

CONFIG = """
runs: 5
warmup: 1
clock: virtual
harnesses: [raw]
providers: {kind: fake}
corpus: {kind: synthetic, per_language: 3}
"""


def test_fake_run_is_identical_twice_and_reports(tmp_path: Path) -> None:
    config = tmp_path / "bench.yaml"
    config.write_text(CONFIG)
    runner = CliRunner()
    outputs: list[str] = []
    for name in ("a.json", "b.json"):
        out = tmp_path / name
        result = runner.invoke(app, ["run", "--config", str(config), "--output", str(out)])
        assert result.exit_code == 0, result.output
        outputs.append(out.read_text())
    assert outputs[0] == outputs[1]
    doc = json.loads(outputs[0])
    assert doc["schema_version"] == "1"
    assert {g["language"] for g in doc["groups"]} == {"en", "ar"}

    report = runner.invoke(app, ["report", "--input", str(tmp_path / "a.json")])
    assert report.exit_code == 0
    assert "| raw | ar |" in report.output


def test_streaming_run_is_identical_twice_and_reports_its_mode(tmp_path: Path) -> None:
    config = tmp_path / "bench.yaml"
    config.write_text(CONFIG + "stt_mode: streaming\n")
    runner = CliRunner()
    outputs: list[str] = []
    for name in ("a.json", "b.json"):
        out = tmp_path / name
        result = runner.invoke(app, ["run", "--config", str(config), "--output", str(out)])
        assert result.exit_code == 0, result.output
        outputs.append(out.read_text())
    assert outputs[0] == outputs[1]
    doc = json.loads(outputs[0])
    assert doc["meta"]["stt_mode"] == "streaming"
    assert doc["meta"]["providers"]["stt"] == "fake-streaming-stt"
    assert all(s["stt_final_ms"] == 200 for s in doc["samples"])
    assert all(s["stt_first_partial_ms"] < 0 for s in doc["samples"])
    assert "Streaming STT" in result.output


def test_real_providers_without_key_fail_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("VBENCH_OPENAI_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    config = tmp_path / "bench.yaml"
    config.write_text("providers: {kind: openai}\nharnesses: [raw]\n")
    result = CliRunner().invoke(app, ["run", "--config", str(config)])
    assert result.exit_code == 2
    assert "VBENCH_OPENAI_API_KEY" in result.output
