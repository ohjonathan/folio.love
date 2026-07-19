"""Shared managed-document creation core for `folio analysis init` and
`folio deliverable init`.

Owns the parts both init commands need exactly once: the library lock spanning
the whole transaction (including registry-corrupt recovery), target validation +
the init scope gate, symlink-safe containment, collision refusal, frontmatter
assembly (canonical relation lists + graph input fingerprint + operator-
authorship receipts), subtype scaffolding, and the atomic document + registry
write with rollback of the created document on failure.

Domain failures raise :class:`folio.envelope.CaptureError`; unknown input target
ids raise :class:`ValueError` (preserving the legacy library API used by
`create_analysis_document`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import yaml

from . import link_authoring as la
from .config import FolioConfig
from .envelope import CaptureError
from .lock import LibraryLockError, library_lock
from .output.diagram_notes import _parse_frontmatter_from_content
from .tracking import registry as registry_mod
from .tracking.registry import RegistryEntry, resolve_within_root


@dataclass(frozen=True)
class ManagedDocSpec:
    doc_type: str                       # "analysis" | "deliverable"
    command: str                        # "analysis.init" | "deliverable.init"
    default_authority: str
    review_flags: tuple[str, ...]
    authoring_source: str
    id_builder: Callable[..., str]      # (client, engagement, subtype, title) -> id
    path_resolver: Callable[..., Path]  # (library_root, client, engagement, subtype, doc_id, target) -> Path
    body_renderer: Callable[[str, str], str]  # (title, subtype) -> body
    tags_builder: Callable[[str], list]       # (subtype) -> [tags]


@dataclass
class ManagedDocResult:
    command: str
    doc_id: str
    output_path: Path
    output_path_rel: str
    doc_type: str
    subtype: str
    authority: str
    client: str
    engagement: str
    relations: dict           # {"draws_from": [...], "depends_on": [...]}
    authored_count: int
    review_status: str
    flagged_note: str
    changed: bool

    def to_result_payload(self) -> dict:
        return {
            "id": self.doc_id,
            "type": self.doc_type,
            "subtype": self.subtype,
            "authority": self.authority,
            "changed": self.changed,
            "scope": f"{self.client}/{self.engagement}",
            "relations": self.relations,
            "authored_count": self.authored_count,
            "review_status": self.review_status,
            "flagged_note": self.flagged_note,
            "output_path": self.output_path_rel,
        }


FLAGGED_NOTE = (
    "Note: this document is review_status: flagged; author edges from it with "
    "`folio links add ... --include-flagged`."
)


def _atomic_write_text(path: Path, content: str) -> None:
    """Atomic tmp-then-replace write that removes its temp file on failure so a
    handled write error leaves no orphan `.tmp`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        tmp_path.replace(path)
    except OSError:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _render_frontmatter(frontmatter: dict) -> str:
    yaml_str = yaml.dump(
        frontmatter, default_flow_style=False, sort_keys=False, allow_unicode=True
    )
    return f"---\n{yaml_str}---"


def _scope_label(client, engagement) -> str:
    if not client:
        return "(unscoped)"
    if not engagement:
        return f"{client}/(no engagement)"
    return f"{client}/{engagement}"


def _classify_init_target(source_client: str, source_engagement: str,
                          target_meta: dict, target_id: str) -> str:
    """Classify one init target against the new document's scope. Raise on
    refusal. No opt-in flag exists at init, so cross-engagement is refused with
    a redirect. Frontmatter-authoritative; redact-after-classify."""
    target_client = target_meta.get("client")
    target_engagement = target_meta.get("engagement")
    target_type = target_meta.get("type")
    source_scope = _scope_label(source_client, source_engagement)

    if not target_client and not target_engagement and target_type == "reference":
        return "global_reference"
    if not target_client:
        raise CaptureError(
            "target_unscoped",
            f"target '{target_id}' has no client scope and is not a global "
            f"reference; refusing to guess its scope.",
        )
    if target_client != source_client:
        raise CaptureError(
            "cross_client_forbidden",
            f"refusing to author a cross-client relation from {source_scope} "
            f"to target '{target_id}'; cross-client relations are never allowed.",
        )
    if not target_engagement:
        if target_type == "context":
            return "same_client_context"
        raise CaptureError(
            "target_unscoped",
            f"target '{target_id}' is same-client but has no engagement and is "
            f"not a context document; refusing to guess its scope.",
        )
    if target_engagement == source_engagement:
        return "in_engagement"
    raise CaptureError(
        "cross_engagement_requires_opt_in",
        f"target '{target_id}' is in a different engagement of the same client; "
        f"create the document, then author this relation with "
        f"`folio links add --cross-engagement`.",
    )


def _target_meta(library_root: Path, entry: dict) -> dict:
    """Frontmatter-authoritative target metadata, registry entry as fallback."""
    markdown_path = entry.get("markdown_path")
    if markdown_path:
        target_md = library_root / markdown_path
        try:
            resolve_within_root(library_root, target_md)
        except ValueError:
            return dict(entry)
        if target_md.exists():
            fm = _parse_frontmatter_from_content(target_md.read_text(encoding="utf-8"))
            if isinstance(fm, dict):
                return fm
    return dict(entry)


def create_managed_document(config: FolioConfig, *, spec: ManagedDocSpec,
                            subtype: str, title: str, client: str, engagement: str,
                            authority: Optional[str] = None,
                            draws_from: Optional[list] = None,
                            depends_on: Optional[list] = None,
                            target: Optional[Path] = None) -> ManagedDocResult:
    library_root = config.library_root.resolve()
    registry_path = library_root / "registry.json"
    authority = authority or spec.default_authority

    draws_from = sorted(dict.fromkeys(draws_from or []))
    depends_on = sorted(dict.fromkeys(depends_on or []))
    input_ids = sorted(dict.fromkeys([*draws_from, *depends_on]))

    try:
        with library_lock(library_root, spec.command):
            registry_data = registry_mod.load_registry(registry_path)
            if registry_data.get("_corrupt"):
                registry_data = registry_mod.rebuild_registry(library_root)
                registry_mod.save_registry(registry_path, registry_data)

            decks = registry_data.get("decks", {})

            # Existence (ValueError, legacy) + init scope gate (CaptureError).
            missing = [tid for tid in input_ids if tid not in decks]
            if missing:
                raise ValueError(
                    f"Unknown input document(s): {', '.join(sorted(missing))}"
                )
            for tid in input_ids:
                _classify_init_target(client, engagement,
                                      _target_meta(library_root, decks[tid]), tid)

            doc_id = spec.id_builder(client=client, engagement=engagement,
                                     subtype=subtype, title=title)
            output_path = spec.path_resolver(
                library_root=library_root, client=client, engagement=engagement,
                subtype=subtype, doc_id=doc_id, target=target)
            try:
                resolve_within_root(library_root, output_path)
            except ValueError:
                raise CaptureError(
                    "path_escape",
                    f"resolved output path escapes the library root: "
                    f"{doc_id}.md",
                )

            if output_path.exists() or doc_id in decks:
                raise CaptureError(
                    "document_exists",
                    f"a document or registry entry already exists for '{doc_id}'; "
                    f"refusing to overwrite.",
                )

            today = _today()
            frontmatter: dict = {
                "id": doc_id,
                "title": title,
                "type": spec.doc_type,
                "subtype": subtype,
                "status": "active",
                "authority": authority,
                "curation_level": "L1",
                "review_status": "flagged",
                "review_flags": list(spec.review_flags),
                "extraction_confidence": None,
                "client": client,
                "engagement": engagement,
                "tags": spec.tags_builder(subtype),
                "created": today,
                "modified": today,
            }
            if draws_from:
                frontmatter["draws_from"] = draws_from
            if depends_on:
                frontmatter["depends_on"] = depends_on

            authored_count = 0
            now_iso = _now_iso()
            for relation, targets in (("depends_on", depends_on), ("draws_from", draws_from)):
                for tid in targets:
                    la.upsert_authored_record(
                        frontmatter, source_id=doc_id, relation=relation,
                        target_id=tid, authoring_source=spec.authoring_source,
                        rationale=la.INIT_RATIONALE, now_iso=now_iso)
                    authored_count += 1
            la.recompute_graph_input_fingerprint(frontmatter, registry_data)

            body = spec.body_renderer(title, subtype)
            content = _render_frontmatter(frontmatter) + "\n\n" + body + "\n"

            md_rel = str(output_path.relative_to(library_root)).replace("\\", "/")
            deck_dir_rel = str(output_path.parent.relative_to(library_root)).replace("\\", "/")
            if deck_dir_rel == ".":
                deck_dir_rel = ""

            output_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                _atomic_write_text(output_path, content)
            except OSError as exc:
                raise CaptureError(
                    "write_failed",
                    f"failed to write document '{doc_id}'; no changes applied.",
                    extra={"recovery": "rolled_back"},
                ) from exc

            entry = RegistryEntry(
                id=doc_id, title=title, markdown_path=md_rel, deck_dir=deck_dir_rel,
                type=spec.doc_type, subtype=subtype, modified=today, client=client,
                engagement=engagement, authority=authority, curation_level="L1",
                staleness_status="current", review_status="flagged",
                review_flags=list(spec.review_flags), extraction_confidence=None)
            registry_data["decks"][doc_id] = entry.to_dict()
            try:
                registry_mod.save_registry(registry_path, registry_data)
            except OSError as exc:
                try:
                    output_path.unlink(missing_ok=True)
                except OSError:
                    raise CaptureError(
                        "write_failed",
                        f"registry write failed AND document rollback failed for "
                        f"'{doc_id}'; the library may be inconsistent — MANUAL "
                        f"RECOVERY REQUIRED.",
                        extra={"recovery": "manual_required"},
                    ) from exc
                raise CaptureError(
                    "write_failed",
                    f"registry write failed for '{doc_id}'; the created document "
                    f"was removed and the library is consistent.",
                    extra={"recovery": "rolled_back"},
                ) from exc

            return ManagedDocResult(
                command=spec.command, doc_id=doc_id, output_path=output_path,
                output_path_rel=md_rel, doc_type=spec.doc_type, subtype=subtype,
                authority=authority, client=client, engagement=engagement,
                relations={"draws_from": draws_from, "depends_on": depends_on},
                authored_count=authored_count, review_status="flagged",
                flagged_note=FLAGGED_NOTE, changed=True)
    except LibraryLockError:
        raise CaptureError(
            "lock_unavailable",
            "the library lock is held by another process; try again shortly.",
        )
