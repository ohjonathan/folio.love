"""Markdown assembly for interaction notes."""

from __future__ import annotations

from typing import Iterable

from ..pipeline.interaction_analysis import (
    InteractionAnalysisResult,
    InteractionFinding,
    InteractionQuote,
)
from ..pipeline.speaker_analytics import SpeakerStats, format_duration
from ..tracking.versions import VersionInfo

_HYPOTHESIS_STUB = (
    "[STUB at L0 — filled during L0→L1 promotion by human, refined at L2 by enrichment]\n"
    "[Prompt: Did this interaction change, support, or challenge any active hypotheses?]"
)


def assemble_interaction(
    *,
    title: str,
    frontmatter: str,
    source_display_path: str,
    version_info: VersionInfo,
    analysis_result: InteractionAnalysisResult,
    raw_transcript: str,
    subtype: str | None = None,
) -> str:
    """Render the markdown body for an interaction note."""

    lines: list[str] = [frontmatter.rstrip(), "", f"# {title}", ""]
    lines.append(
        f"Source transcript: `{source_display_path}` | Version: {version_info.version}"
    )
    lines.append("")

    if "analysis_truncated" in analysis_result.review_flags:
        lines.extend(
            [
                "> [!warning] Analysis Truncated",
                "> An LLM response reached its output-token limit, and no configured profile",
                "> completed the analysis. The incomplete response was discarded; increase the",
                "> provider's `interaction_max_tokens` setting or re-run `folio ingest` with a",
                "> profile that supports a larger output budget.",
                "",
            ]
        )
    elif analysis_result.llm_status != "executed":
        lines.extend(
            [
                "> [!warning] Analysis Unavailable",
                "> LLM analysis did not run for this interaction. Summary and structured findings",
                "> may be incomplete until the note is reprocessed successfully.",
                "",
            ]
        )

    lines.extend(["## Summary", ""])
    if analysis_result.summary:
        lines.extend(analysis_result.summary.splitlines())
    else:
        lines.append("[Summary unavailable — re-run `folio ingest` to populate analysis.]")
    lines.append("")

    if analysis_result.speaker_stats is not None:
        _append_speaker_analytics(lines, analysis_result.speaker_stats)
        lines.append("")

    lines.extend(["## Key Findings", "", "### Claims", ""])
    _append_findings(lines, analysis_result.claims)
    lines.extend(["", "### Data Points", ""])
    _append_findings(lines, analysis_result.data_points)
    lines.extend(["", "### Decisions", ""])
    _append_findings(lines, analysis_result.decisions)
    lines.extend(["", "### Open Questions", ""])
    _append_findings(lines, analysis_result.open_questions)
    if analysis_result.action_items:
        lines.extend(["", _action_header(subtype), ""])
        _append_findings(lines, analysis_result.action_items)
    lines.append("")

    lines.extend(["## Entities Mentioned", "", "### People", ""])
    _append_entities(lines, analysis_result.entities.get("people", []))
    lines.extend(["", "### Departments", ""])
    _append_entities(lines, analysis_result.entities.get("departments", []))
    lines.extend(["", "### Systems", ""])
    _append_entities(lines, analysis_result.entities.get("systems", []))
    lines.extend(["", "### Processes", ""])
    _append_entities(lines, analysis_result.entities.get("processes", []))
    lines.append("")

    lines.extend(["## Quotes / Evidence", ""])
    _append_quotes(lines, analysis_result.notable_quotes)
    lines.append("")

    lines.extend(["## Impact on Hypotheses", "", _HYPOTHESIS_STUB, ""])

    lines.append("> [!quote]- Raw Transcript")
    for row in raw_transcript.splitlines() or [""]:
        lines.append(f"> {row}" if row else ">")

    return "\n".join(lines).rstrip() + "\n"


def _append_findings(lines: list[str], findings: Iterable[InteractionFinding]) -> None:
    items = list(findings)
    if not items:
        lines.append("- None captured.")
        return

    for finding in items:
        lines.append(f"- {finding.statement}")
        lines.append(f"  - quote: \"{finding.quote}\"")
        lines.append(
            f"  - details: {finding.element_type}, {finding.confidence}"
        )
        if finding.speaker:
            lines.append(f"  - speaker: {finding.speaker}")
        if finding.timestamp:
            lines.append(f"  - timestamp: {finding.timestamp}")
        elif finding.timestamp_review:
            lines.append("  - timestamp: needs-review")
        if finding.attribution:
            lines.append(f"  - attribution: {finding.attribution}")
        if finding.owner:
            lines.append(f"  - owner: {finding.owner}")
        if finding.due:
            lines.append(f"  - due: {finding.due}")
        lines.append(f"  - validated: {'yes' if finding.validated else 'no'}")


def _append_entities(lines: list[str], values: Iterable[str]) -> None:
    items = list(values)
    if not items:
        lines.append("- None")
        return
    for item in items:
        lines.append(f"- [[{item}]]")


def _append_quotes(lines: list[str], quotes: Iterable[InteractionQuote]) -> None:
    items = list(quotes)
    if not items:
        lines.append("- None captured.")
        return
    for quote in items:
        lines.append(f"- \"{quote.quote}\"")
        lines.append(f"  - details: {quote.element_type}, {quote.confidence}")
        if quote.speaker:
            lines.append(f"  - speaker: {quote.speaker}")
        if quote.timestamp:
            lines.append(f"  - timestamp: {quote.timestamp}")
        elif quote.timestamp_review:
            lines.append("  - timestamp: needs-review")
        lines.append(f"  - validated: {'yes' if quote.validated else 'no'}")


def _append_speaker_analytics(lines: list[str], stats: SpeakerStats) -> None:
    lines.extend(
        [
            "## Speaker Analytics",
            "",
            "| Speaker | Words | % | Turns | Avg/turn | Talk time | Talk % |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    total_turns = 0
    for speaker_stats in stats.per_speaker.values():
        total_turns += speaker_stats.turn_count
        lines.append(
            "| "
            f"{speaker_stats.speaker} | "
            f"{speaker_stats.word_count:,} | "
            f"{speaker_stats.word_share:.0%} | "
            f"{speaker_stats.turn_count} | "
            f"{speaker_stats.avg_words_per_turn:g} | "
            f"{format_duration(speaker_stats.talk_time_seconds)} | "
            f"{speaker_stats.talk_share:.0%} |"
        )
    average_words = round(stats.total_words / total_turns, 1) if total_turns else 0
    lines.append(
        "| **Total** | "
        f"**{stats.total_words:,}** | "
        "**100%** | "
        f"**{total_turns}** | "
        f"**{average_words:g}** | "
        f"**{format_duration(stats.total_duration_seconds)}** | "
        "**100%** |"
    )
    lines.extend(
        [
            "",
            f"Conversation balance: **{stats.balance_score:.2f}** (1.0 = even split, 0 = monologue); dominant speaker: {stats.dominant_speaker}.",
        ]
    )
    longest = max(
        stats.per_speaker.values(),
        key=lambda item: (item.longest_turn_words, item.word_count),
    )
    lines.append(
        f"Longest monologue: {longest.speaker}, {longest.longest_turn_words} words at {longest.longest_turn_timestamp}."
    )


def _action_header(subtype: str | None) -> str:
    if subtype in {"client_meeting", "expert_interview", "partner_check_in"}:
        return "### Next Steps"
    return "### Action Items"
