"""Managed analysis document initialization and graph input tracking."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from . import link_authoring as la
from .config import FolioConfig
from .managed_docs import ManagedDocSpec
from .naming import derive_engagement_short, sanitize_token
from .tracking import registry
from .tracking.registry import RegistryEntry

ANALYSIS_SUBTYPES = (
    "hypothesis",
    "issue_tree",
    "synthesis",
    "framework_application",
    "digest",
)

_BODY_SECTIONS = [
    "Summary",
    "Key Claims",
    "Open Questions",
    "Related",
]


def build_analysis_id(*, client: str, engagement: str, subtype: str, title: str) -> str:
    client_token = sanitize_token(client)
    engagement_token = sanitize_token(derive_engagement_short(engagement) or engagement)
    title_token = sanitize_token(title)[:48].strip("_") or subtype
    date_str = datetime.now().strftime("%Y%m%d")
    return f"{client_token}_{engagement_token}_analysis_{date_str}_{title_token}"


def resolve_analysis_path(
    *,
    library_root: Path,
    client: str,
    engagement: str,
    subtype: str,
    analysis_id: str,
    target: Optional[Path] = None,
) -> Path:
    if target is not None:
        target = Path(target)
        if target.suffix.lower() == ".md":
            return target.resolve()
        return (target / f"{analysis_id}.md").resolve()

    client_token = sanitize_token(client)
    engagement_token = sanitize_token(derive_engagement_short(engagement) or engagement)
    return (
        library_root
        / client_token
        / engagement_token
        / "analysis"
        / subtype
        / f"{analysis_id}.md"
    ).resolve()


def registry_entry_input_identifier(entry: RegistryEntry) -> tuple[str, str]:
    if entry.source_relative_path is not None:
        return (entry.source_hash or "", str(entry.version or 0))
    sourceless_marker = entry.modified or entry.markdown_path or entry.id
    return (f"sourceless:{sourceless_marker}", str(entry.version or 0))


def compute_graph_input_fingerprint(entries: list[RegistryEntry]) -> str:
    payload = [
        [entry.id, *registry_entry_input_identifier(entry)]
        for entry in sorted(entries, key=lambda item: item.id)
    ]
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def resolve_input_entries(registry_data: dict, target_ids: list[str]) -> list[RegistryEntry]:
    missing = [target_id for target_id in target_ids if target_id not in registry_data.get("decks", {})]
    if missing:
        raise ValueError(f"Unknown input document(s): {', '.join(sorted(missing))}")
    return [
        registry.entry_from_dict(registry_data["decks"][target_id])
        for target_id in sorted(dict.fromkeys(target_ids))
    ]


def create_analysis_document(
    config: FolioConfig,
    *,
    subtype: str,
    title: str,
    client: str,
    engagement: str,
    draws_from: Optional[list[str]] = None,
    depends_on: Optional[list[str]] = None,
    target: Optional[Path] = None,
) -> tuple[str, Path]:
    """Create a managed analysis document (legacy tuple-returning API).

    Delegates to the shared managed-document core. Preserves the legacy
    exception contract: unknown input ids raise ``ValueError`` (message
    ``"Unknown input document(s): ..."``); an existing document/registry id
    raises ``FileExistsError``; other domain failures raise ``ValueError``.
    """
    from .envelope import CaptureError
    from .managed_docs import create_managed_document

    if subtype not in ANALYSIS_SUBTYPES:
        raise ValueError(f"Invalid analysis subtype '{subtype}'")

    try:
        result = create_managed_document(
            config,
            spec=ANALYSIS_SPEC,
            subtype=subtype,
            title=title,
            client=client,
            engagement=engagement,
            draws_from=draws_from,
            depends_on=depends_on,
            target=target,
        )
    except CaptureError as err:
        if err.code == "document_exists":
            raise FileExistsError(err.message) from err
        raise ValueError(err.message) from err
    return result.doc_id, result.output_path


def _render_body(title: str) -> str:
    parts = [f"# {title}", ""]
    for section in _BODY_SECTIONS:
        if section == "Related":
            parts.extend([f"## {section}", "", "<!-- manually curated from canonical relationship fields -->", ""])
        else:
            parts.extend([f"## {section}", "", "TBD.", ""])
    return "\n".join(parts).rstrip()


def _analysis_path_resolver(*, library_root, client, engagement, subtype,
                            doc_id, target=None):
    return resolve_analysis_path(
        library_root=library_root, client=client, engagement=engagement,
        subtype=subtype, analysis_id=doc_id, target=target,
    )


ANALYSIS_SPEC = ManagedDocSpec(
    doc_type="analysis",
    command="analysis.init",
    default_authority="analyzed",
    review_flags=("synthesis_requires_review",),
    authoring_source=la.AUTHORING_SOURCE_ANALYSIS_INIT,
    id_builder=build_analysis_id,
    path_resolver=_analysis_path_resolver,
    body_renderer=lambda title, subtype: _render_body(title),
    tags_builder=lambda subtype: [subtype.replace("_", "-"), "analysis"],
)
