"""Managed deliverable document initialization (`folio deliverable init`).

Creates a source-less managed ``type: deliverable`` document in a deterministic
path convention parallel to managed analyses, with a subtype-appropriate scaffold
that never implies the deliverable is complete or approved. Delegates the
transaction, scope gate, receipts, fingerprint, and containment to
``folio.managed_docs.create_managed_document``.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

from . import link_authoring as la
from .config import FolioConfig
from .managed_docs import ManagedDocResult, ManagedDocSpec, create_managed_document
from .naming import derive_engagement_short, sanitize_token

DELIVERABLE_SUBTYPES = ("deck", "memo", "model", "recommendation")
DELIVERABLE_AUTHORITIES = ("captured", "analyzed", "aligned", "decided")

_DRAFT_BANNER = (
    "<!-- DRAFT deliverable scaffold. review_status: flagged "
    "(deliverable_requires_review). Not an approved or complete deliverable. -->"
)

_SCAFFOLDS = {
    "deck": [
        "## Storyline (Draft)",
        "## Key Messages (Draft)",
        "## Supporting Analysis",
        "## Open Questions",
        "## Related",
    ],
    "memo": [
        "## Bottom Line (Draft)",
        "## Argument",
        "## Evidence",
        "## Risks / Caveats",
        "## Open Questions",
        "## Related",
    ],
    "model": [
        "## Purpose (Draft)",
        "## Assumptions (Unvalidated)",
        "## Structure / Sheets",
        "## Key Outputs (Provisional)",
        "## Open Questions",
        "## Related",
    ],
    "recommendation": [
        "## Recommendation (Draft — not approved)",
        "## Rationale",
        "## Alternatives Considered",
        "## Risks & Dependencies",
        "## Decision Status",
        "## Related",
    ],
}


def build_deliverable_id(*, client: str, engagement: str, subtype: str, title: str) -> str:
    client_token = sanitize_token(client)
    engagement_token = sanitize_token(derive_engagement_short(engagement) or engagement)
    title_token = sanitize_token(title)[:48].strip("_") or subtype
    date_str = datetime.now().strftime("%Y%m%d")
    return f"{client_token}_{engagement_token}_deliverable_{date_str}_{title_token}"


def resolve_deliverable_path(*, library_root: Path, client: str, engagement: str,
                             subtype: str, doc_id: str,
                             target: Optional[Path] = None) -> Path:
    if target is not None:
        target = Path(target)
        if target.suffix.lower() == ".md":
            return target.resolve()
        return (target / f"{doc_id}.md").resolve()
    client_token = sanitize_token(client)
    engagement_token = sanitize_token(derive_engagement_short(engagement) or engagement)
    return (
        library_root
        / client_token
        / engagement_token
        / "deliverable"
        / subtype
        / f"{doc_id}.md"
    ).resolve()


def _render_body(title: str, subtype: str) -> str:
    sections = _SCAFFOLDS.get(subtype, _SCAFFOLDS["memo"])
    lines = [_DRAFT_BANNER, "", f"# {title}", ""]
    for heading in sections:
        lines.append(heading)
        if heading.startswith("## Decision Status"):
            lines.append("")
            lines.append("PENDING — not decided.")
        else:
            lines.append("")
            lines.append("_TBD (draft — not reviewed)._")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _tags(subtype: str) -> list:
    return [subtype, "deliverable"]


DELIVERABLE_SPEC = ManagedDocSpec(
    doc_type="deliverable",
    command="deliverable.init",
    default_authority="captured",
    review_flags=("deliverable_requires_review",),
    authoring_source=la.AUTHORING_SOURCE_DELIVERABLE_INIT,
    id_builder=build_deliverable_id,
    path_resolver=resolve_deliverable_path,
    body_renderer=_render_body,
    tags_builder=_tags,
)


def create_deliverable_document(config: FolioConfig, *, subtype: str, title: str,
                                client: str, engagement: str,
                                authority: str = "captured",
                                draws_from: Optional[list] = None,
                                depends_on: Optional[list] = None,
                                target: Optional[Path] = None) -> ManagedDocResult:
    if subtype not in DELIVERABLE_SUBTYPES:
        raise ValueError(f"Invalid deliverable subtype '{subtype}'")
    return create_managed_document(
        config, spec=DELIVERABLE_SPEC, subtype=subtype, title=title, client=client,
        engagement=engagement, authority=authority, draws_from=draws_from,
        depends_on=depends_on, target=target)
