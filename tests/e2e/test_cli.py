import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from vbench.cli import app
from vbench.config import BenchConfig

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
    assert doc["schema_version"] == "3"
    assert {g["language"] for g in doc["groups"]} == {"en", "ar", "fr", "es"}
    # CPU and memory vary from run to run, so a deterministic run does not measure them.
    assert doc["meta"]["resources"] == "off"
    assert all(g["resources"] is None for g in doc["groups"])

    report = runner.invoke(app, ["report", "--input", str(tmp_path / "a.json")])
    assert report.exit_code == 0
    for language in ("en", "ar", "fr", "es"):
        assert f"| raw | {language} |" in report.output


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


def test_monotonic_run_reports_cpu_and_memory_for_every_harness(tmp_path: Path) -> None:
    config = tmp_path / "bench.yaml"
    config.write_text(
        "runs: 3\nwarmup: 1\nclock: monotonic\nharnesses: [raw, pipecat, livekit]\n"
        "barge_in_after_ms: 0\ncorpus: {kind: synthetic, per_language: 2, duration_ms: 20}\n"
        "providers: {kind: fake, stt_first_partial_ms: 0, stt_final_ms: 1, llm_first_token_ms: 1, "
        "llm_token_interval_ms: 0, tts_first_byte_ms: 1, tts_chunk_interval_ms: 0}\n"
    )
    out = tmp_path / "r.json"
    result = CliRunner().invoke(app, ["run", "--config", str(config), "--output", str(out)])
    assert result.exit_code == 0, result.output
    doc = json.loads(out.read_text())
    assert doc["meta"]["resources"] == "getrusage"
    for group in doc["groups"]:
        resources = group["resources"]
        assert resources["cpu_ms"]["n"] == 3
        assert resources["cpu_ms"]["p50_ms"] >= 0
        assert resources["peak_rss_mb"] > 0
        assert resources["peak_rss_growth_mb"] >= 0
    assert all(s["cpu_ms"] is not None and s["peak_rss_mb"] > 0 for s in doc["samples"])
    assert "## CPU and memory per turn" in result.output
    for harness in ("raw", "pipecat", "livekit"):
        assert f"| {harness} | en |" in result.output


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


REPO = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "path", sorted((REPO / "bench").glob("*.yaml")) + sorted((REPO / "examples").glob("*.yaml"))
)
def test_shipped_configs_are_valid(path: Path) -> None:
    BenchConfig.load(path)


def test_deepgram_cartesia_without_keys_fails_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("DEEPGRAM_API_KEY", "CARTESIA_API_KEY", "OPENAI_API_KEY", "CARTESIA_VOICE_ID"):
        monkeypatch.delenv(f"VBENCH_{name}", raising=False)
    monkeypatch.chdir(tmp_path)
    config = REPO / "bench" / "deepgram-cartesia.yaml"
    result = CliRunner().invoke(app, ["run", "--config", str(config)])
    assert result.exit_code == 2
    assert "VBENCH_DEEPGRAM_API_KEY" in result.output


def test_history_appends_each_release_once(tmp_path: Path) -> None:
    config = tmp_path / "bench.yaml"
    config.write_text(CONFIG)
    runner = CliRunner()
    results = tmp_path / "latest.json"
    history = tmp_path / "out" / "history.json"
    assert runner.invoke(app, ["run", "--config", str(config), "-o", str(results)]).exit_code == 0
    for version in ("0.2.0", "v0.1.0", "0.2.0"):
        args = ["history", "--version", version, "-i", str(results), "-o", str(history)]
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
    doc = json.loads(history.read_text())
    assert [r["version"] for r in doc["releases"]] == ["0.1.0", "0.2.0"]
    assert {p["harness"] for p in doc["releases"][0]["points"]} == {"raw"}
    assert "2 releases" in result.output


def test_history_rejects_a_bad_version(tmp_path: Path) -> None:
    results = REPO / "results" / "latest.json"
    out = tmp_path / "history.json"
    args = ["history", "--version", "next", "-i", str(results), "-o", str(out)]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 2
    assert "not a release version" in result.output
    assert not out.exists()


SWEEP = CONFIG.replace("harnesses: [raw]", "harnesses: [raw, pipecat, livekit]") + (
    "concurrency: [1, 4, 16]\n"
)


def test_concurrency_sweep_completes_and_reports_every_level(tmp_path: Path) -> None:
    config = tmp_path / "bench.yaml"
    config.write_text(SWEEP)
    runner = CliRunner()
    outputs: list[str] = []
    for name in ("a.json", "b.json"):
        out = tmp_path / name
        result = runner.invoke(app, ["run", "--config", str(config), "--output", str(out)])
        assert result.exit_code == 0, result.output
        outputs.append(out.read_text())
    assert outputs[0] == outputs[1]
    doc = json.loads(outputs[0])
    assert doc["meta"]["concurrency"] == [1, 4, 16]
    levels = {(g["harness"], g["language"], g["concurrency"]) for g in doc["groups"]}
    assert levels == {
        (h, lang, c)
        for h in ("raw", "pipecat", "livekit")
        for lang in ("en", "ar", "fr", "es")
        for c in (1, 4, 16)
    }
    # Every session runs every measured turn: 5 runs x sessions per level and language.
    for group in doc["groups"]:
        assert group["stages"]["first_audio"]["n"] == 5 * group["concurrency"]
    sessions = {(s["concurrency"], s["session"]) for s in doc["samples"] if s["harness"] == "raw"}
    assert sessions == {(c, i) for c in (1, 4, 16) for i in range(c)}
    # On virtual time each session has its own clock: concurrency adds no fake wait.
    by_level = {
        g["concurrency"]: g["stages"]["first_audio"]["p50_ms"]
        for g in doc["groups"]
        if g["harness"] == "raw" and g["language"] == "en"
    }
    assert by_level[1] == by_level[4] == by_level[16]
    assert {(o["harness"], o["concurrency"]) for o in doc["overhead"]} == {
        (h, c) for h in ("pipecat", "livekit") for c in (1, 4, 16)
    }

    report = runner.invoke(app, ["report", "--input", str(tmp_path / "a.json")])
    assert report.exit_code == 0
    assert "## Concurrency sweep: time to first audio (ms)" in report.output
    for level in (1, 4, 16):
        assert f"| raw | en | {level} | {5 * level} |" in report.output
        assert f"| livekit | ar | {level} | {5 * level} |" in report.output


def test_concurrency_levels_must_be_distinct_and_in_range() -> None:
    with pytest.raises(ValueError, match="distinct"):
        BenchConfig.model_validate({"concurrency": [4, 4]})
    with pytest.raises(ValueError, match="greater than or equal to 1"):
        BenchConfig.model_validate({"concurrency": [0]})
    with pytest.raises(ValueError, match="less than or equal to 64"):
        BenchConfig.model_validate({"concurrency": [65]})
    with pytest.raises(ValueError, match="at least 1 item"):
        BenchConfig.model_validate({"concurrency": []})
    assert BenchConfig().concurrency == [1]


def _results_with_wer(tmp_path: Path, wer: list[dict[str, object]]) -> Path:
    config = tmp_path / "bench.yaml"
    config.write_text(CONFIG)
    out = tmp_path / "results.json"
    result = CliRunner().invoke(app, ["run", "--config", str(config), "--output", str(out)])
    assert result.exit_code == 0, result.output
    doc = json.loads(out.read_text())
    doc["wer"] = wer
    out.write_text(json.dumps(doc))
    return out


def test_evals_without_wer_says_so(tmp_path: Path) -> None:
    results = _results_with_wer(tmp_path, [])
    result = CliRunner().invoke(app, ["evals", "--input", str(results)])
    assert result.exit_code == 0
    assert "no word error rate" in result.output


def test_evals_needs_telemetry_switched_on(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VBENCH_OTEL_ENABLED", raising=False)
    wer: list[dict[str, object]] = [{"stt": "s", "language": "en", "wer": 0.1, "utterances": 20}]
    results = _results_with_wer(tmp_path, wer)
    result = CliRunner().invoke(app, ["evals", "--input", str(results)])
    assert result.exit_code == 2
    assert "VBENCH_OTEL_ENABLED=true" in result.output
