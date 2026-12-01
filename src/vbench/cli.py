"""`vbench` command line: thin transport over the use cases."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from vbench.adapters.telemetry import configure_telemetry, shutdown_telemetry
from vbench.application.report import render_markdown
from vbench.application.results import ResultsDocument, WerResult
from vbench.application.run_bench import measure_wer, run_bench
from vbench.bootstrap import (
    MissingCredentialsError,
    build_clock,
    build_meta,
    build_plan,
    build_providers,
)
from vbench.config import BenchConfig, FakeProviders, Settings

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
    try:
        providers = build_providers(bench, settings, clock)
    except MissingCredentialsError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    plan = build_plan(bench, providers, clock)
    observer = configure_telemetry(settings)

    async def execute() -> ResultsDocument:
        wer: list[WerResult] = []
        if bench.corpus.kind == "file" and not isinstance(bench.providers, FakeProviders):
            wer = await measure_wer(providers.stt, plan.corpus, plan.languages)
        meta = build_meta(bench, providers, deterministic=bench.clock == "virtual")
        return await run_bench(plan, meta, wer, observer)

    try:
        doc = asyncio.run(execute())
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


corpus_app = typer.Typer(no_args_is_help=True, help="Corpus commands.")
app.add_typer(corpus_app, name="corpus")


@corpus_app.command("fetch")
def corpus_fetch(
    manifest: Annotated[Path, typer.Option(exists=True, dir_okay=False)] = Path(
        "corpus/manifest.json"
    ),
    cache: Annotated[Path, typer.Option()] = Path("corpus/cache"),
) -> None:
    """Download the English and Arabic utterances named by the manifest."""
    import httpx

    from vbench.adapters.corpus_fetch import fetch_corpus

    with httpx.Client(timeout=60, follow_redirects=True) as client:
        corpus = fetch_corpus(manifest, cache, client)
    typer.echo(f"{len(corpus.utterances)} utterances ({corpus.license}) written to {cache}")


def main() -> None:
    app()
