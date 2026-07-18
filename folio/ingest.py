"""Interaction ingestion orchestration."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .config import FolioConfig
from .correspondence import EMAIL_EXTENSIONS
from .converter import _read_existing_frontmatter
from .defaults import DefaultResolutionError, resolve_ingest_metadata
from .llm.model_policy import MODEL_POLICY_VERSION, classify_model
from .llm.runtime import EndpointNotAllowedError
from .naming import (
    build_interaction_artifact_name,
    build_interaction_id,
    derive_engagement_short,
    humanize_token,
    sanitize_token,
)
from .output.frontmatter import (
    generate_interaction,
    resolve_interaction_preserved_metadata,
)
from .output.interaction_markdown import assemble_interaction
from .pipeline.entity_resolution import resolve_interaction_entities
from .pipeline.interaction_analysis import (
    InteractionAnalysisResult,
    analyze_interaction_text,
    normalize_source_text,
)
from .pipeline.speaker_analytics import SpeakerStats, compute_speaker_stats
from .pipeline.transcript_formats import (
    TRANSCRIPT_FORMAT_EXTENSIONS,
    normalize_transcript_text,
)
from .tracking.entities import EntityRegistry, EntityRegistryError
from .tracking import registry, sources, versions
from .tracking.registry import RegistryEntry

SUPPORTED_INGEST_EXTENSIONS = frozenset({".md", ".txt"}) | TRANSCRIPT_FORMAT_EXTENSIONS | EMAIL_EXTENSIONS
_SUPPORTED_EXTENSIONS_LABEL = ".txt, .md, .vtt, .srt, and .eml"
_TARGET_REINGEST_ERROR = "Use --target <existing-note.md> to disambiguate."
_TITLE_H1_RE = re.compile(r"(?m)^#\s+(.+?)\s*$")
logger = logging.getLogger(__name__)


@dataclass
class IngestResult:
    """Result payload for a completed ingest run."""

    interaction_id: str
    output_path: Path
    version: int
    review_status: str
    llm_status: str
    review_flags: list[str] = field(default_factory=list)

    @property
    def degraded(self) -> bool:
        return self.llm_status != "executed"


@dataclass
class _ResolvedIdentity:
    markdown_path: Optional[Path]
    existing_frontmatter: Optional[dict]
    target_dir_override: Optional[Path]
    matched_entry: Optional[RegistryEntry]


class IngestError(RuntimeError):
    """Base ingest failure."""


class IngestAmbiguityError(IngestError):
    """Raised when re-ingest identity is ambiguous."""


class IngestSubtypeMismatchError(IngestError):
    """Raised when an existing interaction matches but subtype differs."""


def ingest_source(
    config: FolioConfig,
    *,
    source_path: Path,
    subtype: str | None = None,
    event_date: date | None = None,
    client: Optional[str] = None,
    engagement: Optional[str] = None,
    participants: Optional[list[str]] = None,
    duration_minutes: Optional[int] = None,
    source_recording: Optional[Path] = None,
    title: Optional[str] = None,
    target: Optional[Path] = None,
    llm_profile: Optional[str] = None,
    note: Optional[str] = None,
    preflight_report: Any | None = None,
) -> IngestResult:
    """Convert a transcript or notes file into an interaction note."""

    source_path = Path(source_path).resolve()
    if not source_path.exists():
        raise FileNotFoundError(f"Source file not found: {source_path}")
    source_extension = source_path.suffix.lower()
    if source_extension not in SUPPORTED_INGEST_EXTENSIONS:
        raise IngestError(
            f"Unsupported source extension '{source_path.suffix}'. "
            f"folio ingest supports {_SUPPORTED_EXTENSIONS_LABEL} transcript sources."
        )
    if source_extension in EMAIL_EXTENSIONS:
        raise IngestError("Use ingest_email() or `folio ingest-email` for .eml sources.")
    preflight_mode = getattr(preflight_report, "llm_mode", None)
    if preflight_mode == "fail":
        raise IngestError(
            "LLM readiness is required, but the configured route is unavailable. "
            "No output was created."
        )
    if duration_minutes is not None and duration_minutes <= 0:
        raise IngestError("--duration-minutes must be a positive integer")
    if source_recording is not None:
        source_recording = Path(source_recording).resolve()
        if not source_recording.exists():
            raise FileNotFoundError(f"Source recording not found: {source_recording}")

    try:
        resolved_metadata = resolve_ingest_metadata(
            config,
            source_path=source_path,
            client=client,
            engagement=engagement,
            subtype=subtype,
            event_date=event_date,
            participants=participants,
            target=target,
        )
    except DefaultResolutionError as exc:
        raise IngestError(str(exc)) from exc
    client = resolved_metadata.client
    engagement = resolved_metadata.engagement
    subtype = resolved_metadata.subtype
    event_date = resolved_metadata.event_date
    participants = resolved_metadata.participants
    target = resolved_metadata.target
    if event_date > date.today():
        raise IngestError(f"Event date cannot be in the future: {event_date.isoformat()}")

    explicit_target_md, target_dir_override = _resolve_target(target)
    library_root = config.library_root.resolve()
    entities_path = library_root / "entities.json"
    registry_data = _load_registry_data(library_root)

    raw_source_text = source_path.read_text(encoding="utf-8-sig")
    normalized_source_body = _normalize_ingest_source_text(
        raw_source_text,
        source_extension=source_extension,
    )
    speaker_stats = compute_speaker_stats(
        normalized_source_body,
        speaker_aliases=_load_speaker_aliases(entities_path),
    )
    source_hash = sources.compute_file_hash(source_path)

    identity = _resolve_existing_identity(
        library_root=library_root,
        registry_data=registry_data,
        source_path=source_path,
        source_hash=source_hash,
        subtype=subtype,
        explicit_target_md=explicit_target_md,
        target_dir_override=target_dir_override,
    )

    resolved_title = _resolve_title(
        explicit_title=title,
        normalized_source_body=normalized_source_body,
        source_stem=source_path.stem,
    )

    interaction_id, output_dir, markdown_path = _resolve_output_identity(
        library_root=library_root,
        registry_data=registry_data,
        source_path=source_path,
        source_hash=source_hash,
        subtype=subtype,
        event_date=event_date,
        client=client,
        engagement=engagement,
        title=resolved_title,
        identity=identity,
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    source_info = sources.compute_source_info(source_path, markdown_path)
    source_recording_relative = None
    if source_recording is not None:
        source_recording_relative = sources.compute_source_info(
            source_recording,
            markdown_path,
        ).relative_path

    prepared_primary, prepared_fallbacks, prepared_clients = _prepared_llm_runtime(
        preflight_report
    )
    profile = prepared_primary or config.llm.resolve_profile(
        llm_profile,
        task="ingest",
    )
    fallback_profiles = (
        list(prepared_fallbacks)
        if prepared_fallbacks is not None
        else config.llm.get_fallbacks(override=llm_profile, task="ingest")
    )
    fallback_specs = [
        (fb.provider, fb.model, fb.api_key_env, fb.base_url_env)
        for fb in fallback_profiles
    ]
    provider_client = prepared_clients[0] if prepared_clients else None
    fallback_provider_clients = prepared_clients[1] if prepared_clients else None

    preflight_reason = _preflight_reason_code(preflight_report)
    if preflight_mode == "skip":
        analysis_result = _degraded_analysis_result(
            "LLM analysis was skipped by readiness preflight"
            + (f" ({preflight_reason})." if preflight_reason else "."),
        )
    else:
        try:
            analysis_result = analyze_interaction_text(
                normalized_source_body,
                subtype,
                provider_name=profile.provider,
                model=profile.model,
                api_key_env=profile.api_key_env,
                base_url_env=profile.base_url_env,
                fallback_profiles=fallback_specs,
                all_provider_settings=config.providers,
                **(
                    {
                        "provider_client": provider_client,
                        "fallback_provider_clients": fallback_provider_clients,
                    }
                    if prepared_clients
                    else {}
                ),
            )
        except EndpointNotAllowedError as exc:
            analysis_result = _degraded_analysis_result(
                f"LLM analysis did not run: {exc}",
            )
    _apply_speaker_analytics_state(
        analysis_result,
        speaker_stats,
        mark_unavailable=_should_flag_speaker_analytics_unavailable(
            normalized_source_body,
            source_extension=source_extension,
        ),
    )

    if preflight_mode != "skip":
        try:
            resolution_result = resolve_interaction_entities(
                entities_path=entities_path,
                extracted_entities=analysis_result.entities,
                source_text=normalized_source_body,
                provider_name=profile.provider,
                model=profile.model,
                api_key_env=profile.api_key_env,
                base_url_env=profile.base_url_env,
                fallback_profiles=fallback_specs,
                all_provider_settings=config.providers,
                **(
                    {
                        "provider_client": provider_client,
                        "fallback_provider_clients": fallback_provider_clients,
                    }
                    if prepared_clients
                    else {}
                ),
            )
        except (EntityRegistryError, OSError) as exc:
            raise IngestError(f"Entity resolution failed: {exc}") from exc

        analysis_result.entities = resolution_result.entities
        for warning in resolution_result.warnings:
            logger.warning("Entity resolution: %s", warning)

    preserved_metadata = resolve_interaction_preserved_metadata(
        existing_frontmatter=identity.existing_frontmatter,
        client=client,
        engagement=engagement,
        participants=participants,
    )
    _warn_ignored_reingest_metadata_overrides(
        existing_frontmatter=identity.existing_frontmatter,
        requested_client=client,
        requested_engagement=engagement,
        requested_participants=participants,
        preserved_metadata=preserved_metadata,
    )

    version_info = versions.compute_version(
        deck_dir=output_dir,
        source_hash=source_info.file_hash,
        source_path=source_info.relative_path,
        slide_count=1,
        new_texts={1: normalized_source_body},
        note=note,
    )

    effective_provider = analysis_result.provider_name or profile.provider
    effective_model = analysis_result.model_name or profile.model
    ingest_llm_metadata = {
            "requested_profile": llm_profile or profile.name,
            "profile": profile.name,
            "provider": effective_provider,
            "model": effective_model,
            "model_policy_version": MODEL_POLICY_VERSION,
            "model_semantic_class": classify_model(
                effective_provider,
                effective_model,
                explicitly_configured=True,
            ),
            "extraction_method": "source_text",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "fallback_used": analysis_result.fallback_used,
            "status": "skipped" if preflight_mode == "skip" else analysis_result.llm_status,
            "pass_strategy": analysis_result.pass_strategy,
            "interaction_requested_max_tokens": analysis_result.interaction_requested_max_tokens,
            "interaction_final_max_tokens": analysis_result.interaction_final_max_tokens,
            "truncation_detected": analysis_result.truncation_detected,
            "truncation_escalation_attempted": analysis_result.truncation_escalation_attempted,
            "truncation_escalation_succeeded": analysis_result.truncation_escalation_succeeded,
            "provider_attempts": list(analysis_result.provider_attempts),
    }
    if preflight_report is not None:
        ingest_llm_metadata["preflight_mode"] = preflight_mode
        ingest_llm_metadata["preflight_reason"] = preflight_reason
    llm_metadata = {"ingest": ingest_llm_metadata}

    frontmatter = generate_interaction(
        interaction_id=interaction_id,
        title=resolved_title,
        subtype=subtype,
        event_date=event_date.isoformat(),
        version_info=version_info,
        source_transcript=source_info.relative_path,
        source_hash=source_info.file_hash,
        analysis_result=analysis_result,
        client=preserved_metadata["client"],
        engagement=preserved_metadata["engagement"],
        participants=preserved_metadata["participants"],
        duration_minutes=duration_minutes,
        source_recording=source_recording_relative,
        existing_frontmatter=identity.existing_frontmatter,
        llm_metadata=llm_metadata,
    )

    markdown = assemble_interaction(
        title=resolved_title,
        frontmatter=frontmatter,
        source_display_path=source_info.relative_path,
        version_info=version_info,
        analysis_result=analysis_result,
        raw_transcript=normalized_source_body,
        subtype=subtype,
    )
    _atomic_write_text(markdown_path, markdown)

    if _is_within(markdown_path, library_root):
        registry_path = library_root / "registry.json"
        registry.upsert_entry(
            registry_path,
            RegistryEntry(
                id=interaction_id,
                title=resolved_title,
                markdown_path=_relative_to_root(markdown_path, library_root),
                deck_dir=_relative_to_root(output_dir, library_root),
                source_relative_path=source_info.relative_path,
                source_hash=source_info.file_hash,
                source_type=None,
                type="interaction",
                version=version_info.version,
                converted=version_info.timestamp,
                modified=version_info.timestamp,
                client=preserved_metadata["client"],
                engagement=preserved_metadata["engagement"],
                authority=identity.existing_frontmatter.get("authority") if identity.existing_frontmatter else "captured",
                curation_level=identity.existing_frontmatter.get("curation_level") if identity.existing_frontmatter else "L0",
                staleness_status="current",
                review_status=analysis_result.review_status,
                review_flags=list(analysis_result.review_flags),
                extraction_confidence=analysis_result.extraction_confidence,
                grounding_summary=analysis_result.grounding_summary,
                speaker_summary=(
                    analysis_result.speaker_stats.to_summary()
                    if analysis_result.speaker_stats
                    else None
                ),
            ),
        )

    return IngestResult(
        interaction_id=interaction_id,
        output_path=markdown_path,
        version=version_info.version,
        review_status=analysis_result.review_status,
        llm_status=analysis_result.llm_status,
        review_flags=list(analysis_result.review_flags),
    )


def _normalize_ingest_source_text(raw_source_text: str, *, source_extension: str) -> str:
    if source_extension in TRANSCRIPT_FORMAT_EXTENSIONS:
        return normalize_transcript_text(raw_source_text, source_extension)
    return normalize_source_text(
        raw_source_text,
        strip_markdown_frontmatter=source_extension == ".md",
    )


def _load_speaker_aliases(entities_path: Path) -> dict[str, str]:
    """Build a lowercased speaker alias map from confirmed person entities."""

    if not entities_path.exists():
        return {}
    try:
        entity_registry = EntityRegistry(entities_path)
        entity_registry.load()
    except EntityRegistryError as exc:
        logger.warning("Speaker analytics skipped entity aliases: %s", exc)
        return {}

    aliases: dict[str, str] = {}
    for _entity_type, _key, entry in entity_registry.iter_entities(entity_type="person"):
        canonical = entry.canonical_name.strip()
        if not canonical or entry.needs_confirmation:
            continue
        aliases[canonical.lower()] = canonical
        for alias in entry.aliases or []:
            cleaned = alias.strip()
            if cleaned:
                aliases[cleaned.lower()] = canonical
    return aliases


def _apply_speaker_analytics_state(
    analysis_result: InteractionAnalysisResult,
    speaker_stats: SpeakerStats | None,
    *,
    mark_unavailable: bool = True,
) -> None:
    analysis_result.speaker_stats = speaker_stats
    if speaker_stats is not None or not mark_unavailable:
        return
    if "speaker_analytics_unavailable" not in analysis_result.review_flags:
        analysis_result.review_flags.append("speaker_analytics_unavailable")
    analysis_result.review_status = "flagged"


def _should_flag_speaker_analytics_unavailable(
    normalized_source_body: str,
    *,
    source_extension: str,
) -> bool:
    if source_extension in TRANSCRIPT_FORMAT_EXTENSIONS:
        return True
    return bool(
        re.search(
            r"(?m)^(?:\[?\d{1,2}:\d{2}(?::\d{2})?|Speaker\s+\d+\s*:)",
            normalized_source_body,
        )
    )


def _warn_ignored_reingest_metadata_overrides(
    *,
    existing_frontmatter: Optional[dict],
    requested_client: Optional[str],
    requested_engagement: Optional[str],
    requested_participants: Optional[list[str]],
    preserved_metadata: dict[str, Optional[str] | list[str] | None],
) -> None:
    if not isinstance(existing_frontmatter, dict):
        return

    preserved_client = preserved_metadata.get("client")
    if requested_client is not None and requested_client != preserved_client:
        logger.warning(
            "Ignoring re-ingest client override '%s'; preserving existing value '%s'.",
            requested_client,
            preserved_client,
        )

    preserved_engagement = preserved_metadata.get("engagement")
    if requested_engagement is not None and requested_engagement != preserved_engagement:
        logger.warning(
            "Ignoring re-ingest engagement override '%s'; preserving existing value '%s'.",
            requested_engagement,
            preserved_engagement,
        )

    preserved_participants = preserved_metadata.get("participants")
    if (
        requested_participants is not None
        and _normalize_participants(requested_participants)
        != _normalize_participants(preserved_participants)
    ):
        logger.warning(
            "Ignoring re-ingest participants override %s; preserving existing value %s.",
            _normalize_participants(requested_participants),
            _normalize_participants(preserved_participants),
        )


def _normalize_participants(values: Optional[list[str] | tuple[str, ...]]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        if not isinstance(value, str):
            continue
        cleaned = value.strip()
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            normalized.append(cleaned)
    return normalized


def _resolve_target(target: Optional[Path]) -> tuple[Optional[Path], Optional[Path]]:
    if target is None:
        return None, None

    target = Path(target)
    if target.exists():
        target = target.resolve()
        if target.is_file():
            if target.suffix.lower() != ".md":
                raise IngestError(f"Target file must be a markdown note: {target}")
            return target, None
        return None, target

    if target.suffix.lower() == ".md":
        raise IngestError(f"Target markdown note does not exist: {target}")

    return None, target.resolve()


def _load_registry_data(library_root: Path) -> dict:
    registry_path = library_root / "registry.json"
    if registry_path.exists():
        data = registry.load_registry(registry_path)
        if data.get("_corrupt"):
            data = registry.rebuild_registry(library_root)
            registry.save_registry(registry_path, data)
        return data
    if library_root.exists():
        data = registry.rebuild_registry(library_root)
        registry.save_registry(registry_path, data)
        return data
    return {"_schema_version": 1, "decks": {}}


def _resolve_existing_identity(
    *,
    library_root: Path,
    registry_data: dict,
    source_path: Path,
    source_hash: str,
    subtype: str,
    explicit_target_md: Optional[Path],
    target_dir_override: Optional[Path],
) -> _ResolvedIdentity:
    if explicit_target_md is not None:
        existing_fm = _read_existing_frontmatter(explicit_target_md)
        if not existing_fm or existing_fm.get("type") != "interaction":
            raise IngestError(f"Target note is not an interaction note: {explicit_target_md}")
        existing_subtype = existing_fm.get("subtype")
        if existing_subtype and existing_subtype != subtype:
            logger.warning(
                "Target note subtype '%s' differs from requested ingest subtype '%s'; reusing explicit --target anyway.",
                existing_subtype,
                subtype,
            )
        return _ResolvedIdentity(
            markdown_path=explicit_target_md,
            existing_frontmatter=existing_fm,
            target_dir_override=None,
            matched_entry=None,
        )

    entries = [
        registry.entry_from_dict(item)
        for item in registry_data.get("decks", {}).values()
        if item.get("type") == "interaction"
    ]

    path_matches = [
        entry for entry in entries
        if _entry_source_matches_path(library_root, entry, source_path)
    ]
    if len(path_matches) > 1:
        raise IngestAmbiguityError(
            f"Multiple interactions reference {source_path}. {_TARGET_REINGEST_ERROR}"
        )
    if len(path_matches) == 1:
        return _resolved_match(path_matches[0], library_root, subtype, target_dir_override)

    hash_matches = [entry for entry in entries if entry.source_hash == source_hash]
    if len(hash_matches) > 1:
        raise IngestAmbiguityError(
            f"Multiple interactions match source hash {source_hash}. {_TARGET_REINGEST_ERROR}"
        )
    if len(hash_matches) == 1:
        return _resolved_match(hash_matches[0], library_root, subtype, target_dir_override)

    return _ResolvedIdentity(
        markdown_path=None,
        existing_frontmatter=None,
        target_dir_override=target_dir_override,
        matched_entry=None,
    )


def _resolved_match(
    entry: RegistryEntry,
    library_root: Path,
    subtype: str,
    target_dir_override: Optional[Path],
) -> _ResolvedIdentity:
    markdown_path = (library_root / entry.markdown_path).resolve()
    existing_fm = _read_existing_frontmatter(markdown_path)
    if existing_fm is None:
        raise IngestError(
            f"Matched registry entry {entry.id} but markdown file is missing or unreadable: {markdown_path}"
        )
    existing_subtype = existing_fm.get("subtype") if existing_fm else None
    if existing_subtype and existing_subtype != subtype:
        raise IngestSubtypeMismatchError(
            f"Existing interaction {entry.id} has subtype '{existing_subtype}', not '{subtype}'."
        )
    return _ResolvedIdentity(
        markdown_path=markdown_path,
        existing_frontmatter=existing_fm,
        target_dir_override=target_dir_override,
        matched_entry=entry,
    )


def _resolve_output_identity(
    *,
    library_root: Path,
    registry_data: dict,
    source_path: Path,
    source_hash: str,
    subtype: str,
    event_date: date,
    client: Optional[str],
    engagement: Optional[str],
    title: str,
    identity: _ResolvedIdentity,
) -> tuple[str, Path, Path]:
    artifact_name = build_interaction_artifact_name(
        event_date=event_date,
        source_stem=source_path.stem,
        source_hash=source_hash,
    )

    if identity.markdown_path is not None:
        existing_fm = identity.existing_frontmatter or {}
        interaction_id = existing_fm.get("id") or build_interaction_id(
            subtype=subtype,
            event_date=event_date,
            descriptor=title,
            client=client,
            engagement=engagement,
        )
        markdown_path = identity.markdown_path
        return interaction_id, markdown_path.parent, markdown_path

    if identity.target_dir_override is not None:
        output_dir = identity.target_dir_override
    else:
        output_dir = _default_output_dir(
            library_root=library_root,
            artifact_name=artifact_name,
            client=client,
            engagement=engagement,
        )

    markdown_path = output_dir / f"{artifact_name}.md"
    if identity.target_dir_override is None and output_dir.exists() and any(output_dir.iterdir()):
        raise IngestError(
            f"Output directory already exists for a different interaction: {output_dir}"
        )
    if markdown_path.exists():
        raise IngestError(
            f"Target markdown already exists. Use --target <existing-note.md> to re-ingest it: {markdown_path}"
        )

    interaction_id = _resolve_unique_interaction_id(
        registry_data=registry_data,
        subtype=subtype,
        event_date=event_date,
        title=title,
        client=client,
        engagement=engagement,
        source_hash=source_hash,
    )
    return interaction_id, output_dir, markdown_path


def _resolve_unique_interaction_id(
    *,
    registry_data: dict,
    subtype: str,
    event_date: date,
    title: str,
    client: Optional[str],
    engagement: Optional[str],
    source_hash: str,
) -> str:
    descriptor = sanitize_token(title)
    candidate = build_interaction_id(
        subtype=subtype,
        event_date=event_date,
        descriptor=descriptor,
        client=client,
        engagement=engagement,
    )
    if candidate not in registry_data.get("decks", {}):
        return candidate
    return build_interaction_id(
        subtype=subtype,
        event_date=event_date,
        descriptor=descriptor,
        client=client,
        engagement=engagement,
        hash_suffix=source_hash[:8],
    )


def _default_output_dir(
    *,
    library_root: Path,
    artifact_name: str,
    client: Optional[str],
    engagement: Optional[str],
) -> Path:
    engagement_short = derive_engagement_short(engagement) if engagement else ""
    if client and engagement:
        return (
            library_root
            / sanitize_token(client)
            / sanitize_token(engagement_short or engagement)
            / "interactions"
            / artifact_name
        )
    if client:
        return library_root / sanitize_token(client) / "interactions" / artifact_name
    return library_root / "interactions" / artifact_name


def _entry_source_matches_path(library_root: Path, entry: RegistryEntry, source_path: Path) -> bool:
    try:
        return registry.resolve_entry_source(library_root, entry) == source_path.resolve()
    except Exception:
        return False


def _resolve_title(
    *,
    explicit_title: Optional[str],
    normalized_source_body: str,
    source_stem: str,
) -> str:
    if explicit_title and explicit_title.strip():
        return explicit_title.strip()

    match = _TITLE_H1_RE.search(normalized_source_body)
    if match:
        return match.group(1).strip()

    return humanize_token(source_stem) or source_stem


def _degraded_analysis_result(message: str) -> InteractionAnalysisResult:
    return InteractionAnalysisResult(
        warnings=[message],
        review_status="flagged",
        review_flags=["analysis_unavailable"],
        extraction_confidence=None,
        grounding_summary={
            "total_claims": 0,
            "high_confidence": 0,
            "medium_confidence": 0,
            "low_confidence": 0,
            "validated": 0,
            "unvalidated": 0,
        },
        pass_strategy="single_pass",
        llm_status="pending",
    )


def _preflight_reason_code(report: Any | None) -> str | None:
    """Return one sanitized LLM preflight reason without serializing a report."""
    if report is None:
        return None
    for check in getattr(report, "checks", ()):
        check_id = getattr(check, "id", "")
        status = getattr(check, "status", "")
        code = getattr(check, "code", "")
        if check_id.startswith("llm.") and status in {"warn", "fail"} and code:
            return str(code)
    return None


def _prepared_llm_runtime(report: Any | None):
    """Return the frozen provider clients carried by an executable report."""
    if getattr(report, "llm_mode", None) != "run":
        return None, None, None
    route = getattr(report, "prepared_route", None)
    primary = getattr(route, "primary", None)
    if primary is None:
        raise IngestError("LLM readiness report is missing its prepared route")

    primary_client = (primary.adapter, primary.client)
    fallbacks = tuple(getattr(route, "fallbacks", ()))
    fallback_clients = [
        (item.adapter, item.client, item.model, item.provider)
        for item in fallbacks
    ]
    return primary, fallbacks, (primary_client, fallback_clients)


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content)
    tmp_path.replace(path)


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _relative_to_root(path: Path, root: Path) -> str:
    return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
