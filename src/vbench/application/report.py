"""Use case: render a results document as a Markdown report."""

from __future__ import annotations

from vbench.application.results import ResultsDocument

_STAGE_LABELS = {
    "stt_first_partial": "STT partial",
    "stt_final": "STT final",
    "llm_first_token": "LLM 1st token",
    "tts_first_byte": "TTS 1st byte",
    "first_audio": "First audio",
}


def _ms(value: float) -> str:
    return f"{value:.1f}"


def _streaming_note(stt_mode: str) -> list[str]:
    if stt_mode != "streaming":
        return []
    return [
        "",
        "Streaming STT: audio is fed in real time, 20 ms at a time. Every time is from end of "
        "speech, so a partial heard while the user was still talking is negative.",
    ]


def _barge_in_after(doc: ResultsDocument) -> str:
    return f"{doc.meta.barge_in_after_ms:g} ms after its first audio"


def _resources_section(doc: ResultsDocument) -> list[str]:
    measured = [(g, g.resources) for g in doc.groups if g.resources]
    if not measured:
        return []
    lines = [
        "",
        "## CPU and memory per turn",
        "",
        "CPU is user plus system time of the whole process during each measured turn "
        "(`getrusage`), in ms. Peak RSS is the process memory high-water mark after the "
        "group, in MiB; harnesses share one process and run in order, so it never falls. "
        "Growth is how far the group's measured turns raised it.",
        "",
        "| Harness | Lang | CPU p50 | CPU p95 | Peak RSS | Growth |",
        "|---|---|---:|---:|---:|---:|",
    ]
    lines += [
        f"| {g.harness} | {g.language} | {_ms(r.cpu_ms.p50_ms)} | {_ms(r.cpu_ms.p95_ms)} "
        f"| {r.peak_rss_mb:.1f} | {r.peak_rss_growth_mb:.1f} |"
        for g, r in measured
    ]
    return lines


def render_markdown(doc: ResultsDocument) -> str:
    meta = doc.meta
    lines = [
        "## Time to first audio (ms, p50 / p95)",
        "",
        f"{meta.runs} measured turns per row after {meta.warmup} warm-up turns; "
        f"clock `{meta.clock}`; commit `{meta.commit}`; {meta.machine}; {meta.created_at}.",
        *_streaming_note(meta.stt_mode),
        "",
        "| Harness | Lang | " + " | ".join(_STAGE_LABELS.values()) + " | Glue |",
        "|---|---|" + "---:|" * (len(_STAGE_LABELS) + 1),
    ]
    for group in doc.groups:
        cells = [
            f"{_ms(group.stages[k].p50_ms)} / {_ms(group.stages[k].p95_ms)}" for k in _STAGE_LABELS
        ]
        glue = f"{_ms(group.glue.p50_ms)} / {_ms(group.glue.p95_ms)}"
        lines.append(
            f"| {group.harness} | {group.language} | " + " | ".join(cells) + f" | {glue} |"
        )
    lines += [
        "",
        "## Time to stop audio after a barge-in (ms)",
        "",
        f"The user talks over each reply {_barge_in_after(doc)}; this is the time from then "
        "until the harness has stopped handing the reply's audio to its output.",
        "",
        "| Harness | Lang | p50 | p95 |",
        "|---|---|---:|---:|",
    ]
    lines += [
        f"| {g.harness} | {g.language} | {_ms(g.stop.p50_ms)} | {_ms(g.stop.p95_ms)} |"
        for g in doc.groups
    ]
    if meta.clock == "virtual":
        lines += [
            "",
            "On the virtual clock this includes fake provider waits of work still running "
            "beside the reply; time to stop is measured on the monotonic clock.",
        ]
    lines += _resources_section(doc)
    if doc.overhead:
        lines += [
            "",
            "## Harness overhead against the raw baseline (ms)",
            "",
            "| Harness | Lang | p50 | p95 |",
            "|---|---|---:|---:|",
        ]
        lines += [
            f"| {o.harness} | {o.language} | {o.p50_ms:+.1f} | {o.p95_ms:+.1f} |"
            for o in doc.overhead
        ]
    if doc.wer:
        lines += [
            "",
            "## Word error rate",
            "",
            "| STT | Lang | WER | Utterances |",
            "|---|---|---:|---:|",
        ]
        lines += [f"| {w.stt} | {w.language} | {w.wer:.3f} | {w.utterances} |" for w in doc.wer]
    return "\n".join(lines) + "\n"
