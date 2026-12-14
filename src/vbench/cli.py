"""`vbench` command line: thin transport over the use cases."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from vbench.adapters.corpus_files import CorpusAudioMissingError
from vbench.adapters.telemetry import configure_telemetry, shutdown_telemetry
from vbench.application.evals import export_wer
from vbench.application.history import (
    HistoryDocument,
    InvalidVersionError,
    append_release,
    summarize,
)
from vbench.application.report import render_markdown
from vbench.application.results import ResultsDocument, WerResult
from vbench.application.run_bench import measure_wer, run_bench
from vbench.bootstrap import (
    MissingCredentialsError,
    build_clock,
    build_meta,
    build_meter,
    build_plan,
    build_providers,
)
from vbench.config import BenchConfig, Settings

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Voice harness latency bench.")


@app.command()
def run(
    config: Annotated[Path, typer.Option("--config", "-c", exists=True, dir_okay=False)],
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
) -> None:
    """Run every configured harness over the corpus and write results JSON."""
    bench = BenchConfig.load(config)
    settings = Settings()
    clock = build_clock(bench)
    meter = build_meter(bench)
    try:
        providers = build_providers(bench, settings, clock)
    except MissingCredentialsError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    try:
        plan = build_plan(bench, providers, clock, meter, settings)
    except CorpusAudioMissingError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    telemetry = configure_telemetry(settings)
    observer = telemetry.turns if telemetry else None

    async def execute() -> ResultsDocument:
        wer: list[WerResult] = []
        if bench.corpus.kind == "file" and not bench.providers_have_fake_stt:
            wer = await measure_wer(providers.stt, plan.corpus, plan.languages)
        meta = build_meta(bench, providers, bench.clock == "virtual", meter)
        return await run_bench(plan, meta, wer, observer)

    try:
        doc = asyncio.run(execute())
        if telemetry:
            export_wer(doc, telemetry.evals)
    finally:
        shutdown_telemetry()
    target = output or bench.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc.model_dump_json(indent=2) + "\n", encoding="utf-8")
    typer.echo(render_markdown(doc))
    typer.echo(f"results written to {target}")


@app.command()
def report(
    input: Annotated[Path, typer.Option("--input", "-i", exists=True, dir_okay=False)] = Path(
        "results/latest.json"
    ),
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
) -> None:
    """Render a results JSON file as a Markdown table."""
    doc = ResultsDocument.model_validate_json(input.read_text(encoding="utf-8"))
    markdown = render_markdown(doc)
    if output:
        output.write_text(markdown, encoding="utf-8")
    typer.echo(markdown, nl=False)


@app.command()
def evals(
    input: Annotated[Path, typer.Option("--input", "-i", exists=True, dir_okay=False)] = Path(
        "results/latest.json"
    ),
) -> None:
    """Send the word error rates in a results JSON file as OpenTelemetry evaluation events."""
    doc = ResultsDocument.model_validate_json(input.read_text(encoding="utf-8"))
    if not doc.wer:
        typer.echo(f"no word error rate in {input}: fake and replayed STT do not measure one")
        return
    telemetry = configure_telemetry(Settings())
    if telemetry is None:
        typer.echo("error: set VBENCH_OTEL_ENABLED=true to send events", err=True)
        raise typer.Exit(2)
    try:
        sent = export_wer(doc, telemetry.evals)
    finally:
        shutdown_telemetry()
    typer.echo(f"{sent} gen_ai.evaluation.result events sent for commit {doc.meta.commit}")


@app.command()
def history(
    version: Annotated[str, typer.Option("--version", "-v", help="Release version, e.g. 0.7.0.")],
    input: Annotated[Path, typer.Option("--input", "-i", exists=True, dir_okay=False)] = Path(
        "results/latest.json"
    ),
    output: Annotated[Path, typer.Option("--output", "-o", dir_okay=False)] = Path(
        "results/history.json"
    ),
) -> None:
    """Append a summary of a results JSON file to the release history."""
    doc = ResultsDocument.model_validate_json(input.read_text(encoding="utf-8"))
    try:
        summary = summarize(doc, version)
    except InvalidVersionError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    current = (
        HistoryDocument.model_validate_json(output.read_text(encoding="utf-8"))
        if output.exists()
        else HistoryDocument()
    )
    updated = append_release(current, summary)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(updated.model_dump_json(indent=2) + "\n", encoding="utf-8")
    typer.echo(f"v{summary.version} added to {output} ({len(updated.releases)} releases)")


corpus_app = typer.Typer(no_args_is_help=True, help="Corpus commands.")
app.add_typer(corpus_app, name="corpus")


MANIFEST = Path("corpus/manifest.json")
LOCK = Path("corpus/utterances.json")


@corpus_app.command("fetch")
def corpus_fetch(
    manifest: Annotated[Path, typer.Option(exists=True, dir_okay=False)] = MANIFEST,
    lock: Annotated[Path, typer.Option(dir_okay=False)] = LOCK,
    cache: Annotated[Path, typer.Option()] = Path("corpus/cache"),
    update: Annotated[
        bool, typer.Option(help="Rewrite the lock file instead of checking against it.")
    ] = False,
) -> None:
    """Download the utterances named by the manifest and check them against the lock file."""
    import httpx

    from vbench.adapters.corpus_fetch import fetch_corpus
    from vbench.adapters.corpus_files import lock_drift, read_lock, write_lock

    with httpx.Client(timeout=60, follow_redirects=True) as client:
        corpus = fetch_corpus(manifest, lock.parent, cache, client)
    count = f"{len(corpus.utterances)} utterances ({corpus.license})"
    if update or not lock.exists():
        write_lock(lock, corpus)
        typer.echo(f"{count} fetched to {cache}; lock written to {lock}")
        return
    drift = lock_drift(read_lock(lock), corpus)
    for line in drift:
        typer.echo(f"drift: {line}", err=True)
    if drift:
        typer.echo(f"{len(drift)} differences from {lock}; rerun with --update to accept them")
        raise typer.Exit(1)
    typer.echo(f"{count} fetched to {cache}; matches {lock}")


@corpus_app.command("check")
def corpus_check(
    manifest: Annotated[Path, typer.Option(exists=True, dir_okay=False)] = MANIFEST,
    lock: Annotated[Path, typer.Option(exists=True, dir_okay=False)] = LOCK,
) -> None:
    """Check the committed lock file against the manifest, offline."""
    from vbench.adapters.corpus_files import CorpusManifest, lock_problems, read_lock

    rule = CorpusManifest.model_validate_json(manifest.read_text(encoding="utf-8"))
    problems = lock_problems(read_lock(lock), rule)
    for problem in problems:
        typer.echo(f"problem: {problem}", err=True)
    if problems:
        raise typer.Exit(1)
    typer.echo(f"{lock} matches {manifest}")


def main() -> None:
    app()
