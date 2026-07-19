"""Operator-authored dependency-relation capture core.

Implements ``folio links add`` / ``folio links remove`` (spec
`folio_relation_capture_operations_spec.md` §6–§10): validation decision trees,
the frontmatter-authoritative scope classifier (redact-after-classify), the
idempotency short-circuit, and the atomic document + registry transaction with
byte-snapshot rollback.

Public entry points raise :class:`folio.envelope.CaptureError` for domain
failures and return a :class:`CaptureResult` on success (including idempotent
no-ops).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from . import link_authoring as la
from . import links
from .config import FolioConfig
from .enrich import _replace_frontmatter
from .envelope import CaptureError
from .lock import LibraryLockError, library_lock
from .output.diagram_notes import _parse_frontmatter_from_content
from .tracking import registry as registry_mod
from .tracking.registry import resolve_within_root

DEPENDENCY_RELATIONS = ("depends_on", "draws_from")


@dataclass
class CaptureResult:
    command: str          # "links.add" | "links.remove"
    result: dict          # envelope "result" payload
    changed: bool


# --------------------------------------------------------------------------- #
# Time helpers (module-level so tests can monkeypatch)
# --------------------------------------------------------------------------- #

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


# --------------------------------------------------------------------------- #
# Registry / document loading
# --------------------------------------------------------------------------- #

def _load_registry_or_raise(registry_path: Path) -> dict:
    # Fail closed: a missing registry is registry_corrupt for link mutations
    # (never a valid empty library — that would misreport source_not_found).
    if not registry_path.exists():
        raise CaptureError(
            "registry_corrupt",
            "registry.json is missing; run `folio refresh` to build it before "
            "authoring relations.",
        )
    data = registry_mod.load_registry(registry_path)
    if data.get("_corrupt"):
        raise CaptureError(
            "registry_corrupt",
            "registry.json is missing required structure or is corrupt; "
            "run `folio refresh` to rebuild it before authoring relations.",
        )
    return data


def _require_source_entry(registry_data: dict, source_id: str) -> dict:
    entry = registry_data.get("decks", {}).get(source_id)
    if not entry:
        raise CaptureError(
            "source_not_found",
            f"source id '{source_id}' is not registered (exact registered ids "
            f"only; no title matching).",
        )
    return entry


def _read_source_doc(library_root: Path, entry: dict, source_id: str) -> tuple[Path, str, dict]:
    """Return (path, content, frontmatter) for the source doc or raise.

    Enforces symlink-safe containment and frontmatter id integrity.
    """
    markdown_path = entry.get("markdown_path")
    if not markdown_path:
        raise CaptureError(
            "frontmatter_corrupt",
            f"source '{source_id}' has no markdown path in the registry.",
        )
    source_md = library_root / markdown_path
    try:
        resolve_within_root(library_root, source_md)
    except ValueError:
        raise CaptureError(
            "path_escape",
            f"source '{source_id}' resolves outside the library root.",
        )
    if not source_md.exists():
        raise CaptureError(
            "frontmatter_corrupt",
            f"source document for '{source_id}' is missing on disk.",
        )
    try:
        content = source_md.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise CaptureError(
            "frontmatter_corrupt",
            f"source '{source_id}' is unreadable or not valid UTF-8.",
        )
    fm = _parse_frontmatter_from_content(content)
    if not isinstance(fm, dict):
        raise CaptureError(
            "frontmatter_corrupt",
            f"source '{source_id}' has unreadable frontmatter.",
        )
    if fm.get("id") != source_id:
        raise CaptureError(
            "frontmatter_corrupt",
            f"source '{source_id}' frontmatter id does not match the registry id.",
        )
    return source_md, content, fm


def _target_meta(library_root: Path, registry_data: dict, target_id: str) -> dict:
    """Frontmatter-authoritative metadata for a target (fails closed).

    Reads the target's frontmatter to *classify* it. On a containment violation
    it raises ``path_escape`` and NEVER falls back to the (possibly stale)
    registry row — otherwise a symlinked-outside target could be classified as
    same-client. A missing / unreadable / malformed target, or one whose
    frontmatter id disagrees with the registry id, raises ``frontmatter_corrupt``.
    All messages echo only the operator-supplied target id (redact-after-
    classify): no target title, scope, path, or outside content is disclosed.
    """
    entry = registry_data.get("decks", {}).get(target_id, {})
    markdown_path = entry.get("markdown_path")
    if not markdown_path:
        raise CaptureError(
            "frontmatter_corrupt",
            f"target '{target_id}' has no markdown path in the registry.",
        )
    target_md = library_root / markdown_path
    try:
        resolve_within_root(library_root, target_md)
    except ValueError:
        raise CaptureError(
            "path_escape",
            f"target '{target_id}' resolves outside the library root.",
        )
    if not target_md.exists():
        raise CaptureError(
            "frontmatter_corrupt",
            f"target document for '{target_id}' is missing on disk.",
        )
    try:
        raw = target_md.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise CaptureError(
            "frontmatter_corrupt",
            f"target '{target_id}' is unreadable or not valid UTF-8.",
        )
    fm = _parse_frontmatter_from_content(raw)
    if not isinstance(fm, dict):
        raise CaptureError(
            "frontmatter_corrupt",
            f"target '{target_id}' has unreadable or malformed frontmatter.",
        )
    if fm.get("id") != target_id:
        raise CaptureError(
            "frontmatter_corrupt",
            f"target '{target_id}' frontmatter id does not match the registry id.",
        )
    return fm


# --------------------------------------------------------------------------- #
# Scope classification (frontmatter-authoritative; redact-after-classify)
# --------------------------------------------------------------------------- #

def _classify_add_scope(source_fm: dict, target_meta: dict, target_id: str,
                        source_id: str, *, cross_engagement: bool) -> str:
    """Return a scope label or raise a CaptureError.

    First matching condition wins. Cross-client refusal echoes only the
    operator-supplied target id and the source scope — never any field read
    from the target.
    """
    source_client = source_fm.get("client")
    source_engagement = source_fm.get("engagement")
    target_client = target_meta.get("client")
    target_engagement = target_meta.get("engagement")
    target_type = target_meta.get("type")

    source_scope = _scope_label(source_client, source_engagement)

    # 1. Globally scoped reference.
    if not target_client and not target_engagement and target_type == "reference":
        return "global_reference"

    # 2. Unscoped, non-reference target with no client — cannot place safely.
    if not target_client:
        raise CaptureError(
            "target_unscoped",
            f"target '{target_id}' has no client scope and is not a global "
            f"reference; refusing to guess its scope.",
        )

    # 3. Cross-client — always refused, no target metadata disclosed.
    if target_client != source_client:
        raise CaptureError(
            "cross_client_forbidden",
            f"refusing to author a cross-client relation from {source_scope} "
            f"to target '{target_id}'; cross-client relations are never allowed.",
        )

    # 4. Same client, target has no engagement.
    if not target_engagement:
        if target_type == "context":
            return "same_client_context"
        raise CaptureError(
            "target_unscoped",
            f"target '{target_id}' is same-client but has no engagement and is "
            f"not a context document; refusing to guess its scope.",
        )

    # 5. Same client, same engagement.
    if target_engagement == source_engagement:
        return "in_engagement"

    # 6. Same client, different engagement.
    if not cross_engagement:
        raise CaptureError(
            "cross_engagement_requires_opt_in",
            f"target '{target_id}' is in a different engagement of the same "
            f"client; pass --cross-engagement to author this relation.",
        )
    return "cross_engagement"


def _scope_label(client, engagement) -> str:
    if not client:
        return "(unscoped)"
    if not engagement:
        return f"{client}/(no engagement)"
    return f"{client}/{engagement}"


def _flagged_gate(source_fm: dict, target_meta: dict, *, include_flagged: bool) -> None:
    if include_flagged:
        return
    source_flagged = links._is_flagged(source_fm.get("review_status"))
    target_flagged = links._is_flagged(target_meta.get("review_status"))
    if source_flagged or target_flagged:
        which = []
        if source_flagged:
            which.append("source")
        if target_flagged:
            which.append("target")
        verb = "are" if len(which) > 1 else "is"
        raise CaptureError(
            "flagged_input_requires_opt_in",
            f"{' and '.join(which)} {verb} flagged (review_status: flagged); pass "
            f"--include-flagged to author this relation.",
        )


# --------------------------------------------------------------------------- #
# Atomic document + registry transaction with byte-snapshot rollback
# --------------------------------------------------------------------------- #

def _atomic_write_text(path: Path, content: str) -> None:
    """Atomic tmp-then-replace write that cleans up its temp file on failure so a
    handled write error leaves no orphan `.tmp` (byte-identical invariant)."""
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


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    tmp_path = path.with_suffix(path.suffix + ".rollback.tmp")
    try:
        tmp_path.write_bytes(data)
        tmp_path.replace(path)
    except OSError:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _apply_write(source_md: Path, new_content: str, registry_path: Path,
                 registry_data: dict, source_id: str) -> None:
    """Write the document (atomic) then the registry (atomic), rolling the
    document back to its exact prior bytes if the registry write fails."""
    original_doc_bytes = source_md.read_bytes()
    try:
        _atomic_write_text(source_md, new_content)
    except OSError as exc:
        # Document write failed atomically; registry never touched → library
        # is byte-identical.
        raise CaptureError(
            "write_failed",
            f"failed to write document '{source_id}'; no changes applied.",
            extra={"recovery": "rolled_back"},
        ) from exc

    try:
        registry_mod.save_registry(registry_path, registry_data)
    except OSError as exc:
        # Document changed but registry write failed → restore the document.
        try:
            _atomic_write_bytes(source_md, original_doc_bytes)
        except OSError:
            raise CaptureError(
                "write_failed",
                f"registry write failed AND document rollback failed for "
                f"'{source_id}'; the library may be inconsistent — MANUAL "
                f"RECOVERY REQUIRED.",
                extra={"recovery": "manual_required"},
            ) from exc
        raise CaptureError(
            "write_failed",
            f"registry write failed for '{source_id}'; the document change was "
            f"rolled back and the library is consistent.",
            extra={"recovery": "rolled_back"},
        ) from exc


# --------------------------------------------------------------------------- #
# Public entry points
# --------------------------------------------------------------------------- #

def add_relationship(config: FolioConfig, source_id: str, target_id: str, *,
                     relation: str, reason: str,
                     cross_engagement: bool = False,
                     include_flagged: bool = False) -> CaptureResult:
    library_root = config.library_root.resolve()
    registry_path = library_root / "registry.json"

    registry_data = _load_registry_or_raise(registry_path)
    entry = _require_source_entry(registry_data, source_id)
    source_md, _content, fm = _read_source_doc(library_root, entry, source_id)

    if fm.get("type") not in ("analysis", "deliverable"):
        raise CaptureError(
            "source_type_invalid",
            f"source '{source_id}' has type '{fm.get('type')}'; relations can "
            f"only be authored from analysis or deliverable documents.",
        )
    if source_id == target_id:
        raise CaptureError(
            "self_link", f"source and target are the same document ('{source_id}')."
        )
    if target_id not in registry_data.get("decks", {}):
        raise CaptureError(
            "target_not_found",
            f"target id '{target_id}' is not registered (exact registered ids "
            f"only; no title matching).",
        )

    present = (relation, target_id) in links.canonical_relationship_targets(fm)
    if present:
        # Idempotent no-op: no lock, no write, no receipt, no scope/flagged gate.
        origin = la.compute_previous_origin(
            fm, source_is_digest=_is_digest(fm), relation=relation, target_id=target_id
        )
        return CaptureResult(
            command="links.add",
            changed=False,
            result=_add_result(source_id, relation, target_id, changed=False,
                               origin=origin, scope=None,
                               relationship_id=None,
                               output_path=entry.get("markdown_path"),
                               cross_engagement=cross_engagement,
                               include_flagged=include_flagged),
        )

    # Real change → all write-gating decisions under the lock.
    try:
        with library_lock(library_root, "links add"):
            registry_data = _load_registry_or_raise(registry_path)
            entry = _require_source_entry(registry_data, source_id)
            source_md, content, fm = _read_source_doc(library_root, entry, source_id)

            # Re-check target existence under the lock (close the pre-lock window).
            if target_id not in registry_data.get("decks", {}):
                raise CaptureError(
                    "target_not_found",
                    f"target id '{target_id}' is not registered (exact registered "
                    f"ids only; no title matching).",
                )

            # Collapse to no-op if a concurrent writer already added the edge.
            if (relation, target_id) in links.canonical_relationship_targets(fm):
                origin = la.compute_previous_origin(
                    fm, source_is_digest=_is_digest(fm), relation=relation,
                    target_id=target_id)
                return CaptureResult(
                    command="links.add", changed=False,
                    result=_add_result(source_id, relation, target_id, changed=False,
                                       origin=origin, scope=None, relationship_id=None,
                                       output_path=entry.get("markdown_path"),
                                       cross_engagement=cross_engagement,
                                       include_flagged=include_flagged))

            target_meta = _target_meta(library_root, registry_data, target_id)
            scope = _classify_add_scope(fm, target_meta, target_id, source_id,
                                        cross_engagement=cross_engagement)
            _flagged_gate(fm, target_meta, include_flagged=include_flagged)

            links._add_canonical_relationship(fm, relation, target_id)
            relationship_id = la.upsert_authored_record(
                fm, source_id=source_id, relation=relation, target_id=target_id,
                authoring_source=la.AUTHORING_SOURCE_LINKS_ADD, rationale=reason,
                now_iso=_now_iso())
            la.recompute_graph_input_fingerprint(fm, registry_data)

            new_modified = _today()
            fm["modified"] = new_modified
            registry_data["decks"][source_id]["modified"] = new_modified

            new_content = _replace_frontmatter(content, fm)
            _apply_write(source_md, new_content, registry_path, registry_data, source_id)

            return CaptureResult(
                command="links.add", changed=True,
                result=_add_result(source_id, relation, target_id, changed=True,
                                   origin="operator_authored", scope=scope,
                                   relationship_id=relationship_id,
                                   output_path=entry.get("markdown_path"),
                                   cross_engagement=cross_engagement,
                                   include_flagged=include_flagged))
    except LibraryLockError:
        raise CaptureError(
            "lock_unavailable",
            "the library lock is held by another process; try again shortly.",
        )


def remove_relationship(config: FolioConfig, source_id: str, target_id: str, *,
                        relation: str, reason: str) -> CaptureResult:
    library_root = config.library_root.resolve()
    registry_path = library_root / "registry.json"

    registry_data = _load_registry_or_raise(registry_path)
    entry = _require_source_entry(registry_data, source_id)
    source_md, _content, fm = _read_source_doc(library_root, entry, source_id)

    present = (relation, target_id) in links.canonical_relationship_targets(fm)
    if not present:
        # Idempotent no-op: no lock, no write, no removal receipt.
        return CaptureResult(
            command="links.remove", changed=False,
            result=_remove_result(source_id, relation, target_id, changed=False,
                                   previous_origin=None, relationship_id=None,
                                   removed_authorship_count=0,
                                   removed_confirmation_count=0,
                                   output_path=entry.get("markdown_path")))

    try:
        with library_lock(library_root, "links remove"):
            registry_data = _load_registry_or_raise(registry_path)
            entry = _require_source_entry(registry_data, source_id)
            source_md, content, fm = _read_source_doc(library_root, entry, source_id)

            if (relation, target_id) not in links.canonical_relationship_targets(fm):
                return CaptureResult(
                    command="links.remove", changed=False,
                    result=_remove_result(source_id, relation, target_id, changed=False,
                                          previous_origin=None, relationship_id=None,
                                          removed_authorship_count=0,
                                          removed_confirmation_count=0,
                                          output_path=entry.get("markdown_path")))

            source_is_digest = _is_digest(fm)
            previous_origin = la.compute_previous_origin(
                fm, source_is_digest=source_is_digest, relation=relation,
                target_id=target_id)
            prior_record = la.find_authored_record(fm, relation, target_id)
            prior_relationship_id = (prior_record.get("relationship_id")
                                     if prior_record else None)

            links._remove_canonical_relationship(fm, relation, target_id)
            removed_authored = la.remove_authored_records(fm, relation, target_id)
            removed_confirmed = la.remove_confirmed_records(fm, relation, target_id)
            relationship_id = la.append_removed_record(
                fm, source_id=source_id, relation=relation, target_id=target_id,
                removal_source=la.REMOVAL_SOURCE_LINKS_REMOVE, rationale=reason,
                previous_origin=previous_origin, now_iso=_now_iso(),
                prior_relationship_id=prior_relationship_id)
            la.recompute_graph_input_fingerprint(fm, registry_data)

            new_modified = _today()
            fm["modified"] = new_modified
            registry_data["decks"][source_id]["modified"] = new_modified

            new_content = _replace_frontmatter(content, fm)
            _apply_write(source_md, new_content, registry_path, registry_data, source_id)

            return CaptureResult(
                command="links.remove", changed=True,
                result=_remove_result(source_id, relation, target_id, changed=True,
                                      previous_origin=previous_origin,
                                      relationship_id=relationship_id,
                                      removed_authorship_count=len(removed_authored),
                                      removed_confirmation_count=len(removed_confirmed),
                                      output_path=entry.get("markdown_path")))
    except LibraryLockError:
        raise CaptureError(
            "lock_unavailable",
            "the library lock is held by another process; try again shortly.",
        )


# --------------------------------------------------------------------------- #
# Result payload builders
# --------------------------------------------------------------------------- #

def _is_digest(fm: dict) -> bool:
    return fm.get("subtype") == "digest"


def _add_result(source_id, relation, target_id, *, changed, origin, scope,
                relationship_id, output_path, cross_engagement, include_flagged) -> dict:
    return {
        "source_id": source_id,
        "relation": relation,
        "target_id": target_id,
        "changed": changed,
        "origin": origin,
        "scope": scope,
        "relationship_id": relationship_id,
        "output_path": output_path,
        "cross_engagement_opt_in": cross_engagement,
        "include_flagged": include_flagged,
    }


def _remove_result(source_id, relation, target_id, *, changed, previous_origin,
                   relationship_id, removed_authorship_count,
                   removed_confirmation_count, output_path) -> dict:
    return {
        "source_id": source_id,
        "relation": relation,
        "target_id": target_id,
        "changed": changed,
        "previous_origin": previous_origin,
        "scope": None,
        "relationship_id": relationship_id,
        "removed_authorship_count": removed_authorship_count,
        "removed_confirmation_count": removed_confirmation_count,
        "output_path": output_path,
    }
