"""Operator-authorship provenance primitives (pure, no I/O).

Reads and writes the reserved ``_llm_metadata.links`` namespace:

- ``authored_relationships`` — truthful operator-authorship receipts.
- ``removed_relationships`` — append-only removal receipts.

These helpers operate purely on an in-memory frontmatter dict (``fm``) and a
loaded registry dict; they never touch the filesystem. They are shared by the
``folio links add``/``remove`` capture core and by the managed-document
initialization core (``folio analysis init`` / ``folio deliverable init``).

No operator names, machine usernames, or other personal identity are ever
stored. ``relationship_id`` is a stable content hash.
"""

from __future__ import annotations

import hashlib
import json
from typing import Optional

# Truthful, command-specific authoring sources.
AUTHORING_SOURCE_LINKS_ADD = "folio links add"
AUTHORING_SOURCE_ANALYSIS_INIT = "folio analysis init"
AUTHORING_SOURCE_DELIVERABLE_INIT = "folio deliverable init"
REMOVAL_SOURCE_LINKS_REMOVE = "folio links remove"

# Neutral initialization rationale used by the init commands.
INIT_RATIONALE = "Relation supplied at document initialization."

_DEPENDENCY_INPUT_FIELDS = ("depends_on", "draws_from")


def mint_relationship_id(source_id: str, relation: str, target_id: str,
                         authoring_source: str) -> str:
    """Stable id derived from (source_id, relation, target_id, authoring_source).

    Frozen serialization (spec §8.1): the UTF-8 bytes of
    ``json.dumps([...], ensure_ascii=False, separators=(",", ":"))``.
    """
    payload = json.dumps(
        [source_id, relation, target_id, authoring_source],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def _links_meta(fm: dict, *, create: bool) -> Optional[dict]:
    llm_meta = fm.get("_llm_metadata")
    if not isinstance(llm_meta, dict):
        if not create:
            return None
        fm["_llm_metadata"] = {}
        llm_meta = fm["_llm_metadata"]
    links_meta = llm_meta.get("links")
    if not isinstance(links_meta, dict):
        if not create:
            return None
        llm_meta["links"] = {}
        links_meta = llm_meta["links"]
    return links_meta


def _authored_list(fm: dict, *, create: bool) -> Optional[list]:
    links_meta = _links_meta(fm, create=create)
    if links_meta is None:
        return None
    authored = links_meta.get("authored_relationships")
    if not isinstance(authored, list):
        if not create:
            return None
        links_meta["authored_relationships"] = []
        authored = links_meta["authored_relationships"]
    return authored


def _removed_list(fm: dict, *, create: bool) -> Optional[list]:
    links_meta = _links_meta(fm, create=create)
    if links_meta is None:
        return None
    removed = links_meta.get("removed_relationships")
    if not isinstance(removed, list):
        if not create:
            return None
        links_meta["removed_relationships"] = []
        removed = links_meta["removed_relationships"]
    return removed


def _confirmed_list(fm: dict, *, create: bool) -> Optional[list]:
    links_meta = _links_meta(fm, create=create)
    if links_meta is None:
        return None
    confirmed = links_meta.get("confirmed_relationships")
    if not isinstance(confirmed, list):
        if not create:
            return None
        links_meta["confirmed_relationships"] = []
        confirmed = links_meta["confirmed_relationships"]
    return confirmed


def find_authored_record(fm: dict, relation: str, target_id: str) -> Optional[dict]:
    authored = _authored_list(fm, create=False)
    if not authored:
        return None
    for record in authored:
        if (isinstance(record, dict)
                and record.get("relation") == relation
                and record.get("target_id") == target_id):
            return record
    return None


def find_confirmed_record(fm: dict, relation: str, target_id: str) -> Optional[dict]:
    confirmed = _confirmed_list(fm, create=False)
    if not confirmed:
        return None
    for record in confirmed:
        if (isinstance(record, dict)
                and record.get("relation") == relation
                and record.get("target_id") == target_id):
            return record
    return None


def upsert_authored_record(fm: dict, *, source_id: str, relation: str,
                           target_id: str, authoring_source: str,
                           rationale: str, now_iso: str) -> str:
    """Add or update the operator-authorship receipt for one edge.

    Deterministically ordered by ``relationship_id``. Returns the
    ``relationship_id``.
    """
    relationship_id = mint_relationship_id(source_id, relation, target_id,
                                           authoring_source)
    record = {
        "relationship_id": relationship_id,
        "relation": relation,
        "target_id": target_id,
        "authoring_source": authoring_source,
        "rationale": rationale,
        "authored_at": now_iso,
    }
    authored = _authored_list(fm, create=True)
    for idx, existing in enumerate(authored):
        if (isinstance(existing, dict)
                and existing.get("relationship_id") == relationship_id):
            authored[idx] = record
            break
    else:
        authored.append(record)
    authored.sort(key=lambda item: str(item.get("relationship_id", "")))
    return relationship_id


def remove_authored_records(fm: dict, relation: str, target_id: str) -> list[dict]:
    """Remove authored receipts matching the exact (relation, target_id)."""
    authored = _authored_list(fm, create=False)
    if not authored:
        return []
    removed = [r for r in authored
               if isinstance(r, dict)
               and r.get("relation") == relation
               and r.get("target_id") == target_id]
    if removed:
        kept = [r for r in authored if r not in removed]
        authored[:] = kept
    return removed


def remove_confirmed_records(fm: dict, relation: str, target_id: str) -> list[dict]:
    """Remove proposal-confirmation receipts matching (relation, target_id)."""
    confirmed = _confirmed_list(fm, create=False)
    if not confirmed:
        return []
    removed = [r for r in confirmed
               if isinstance(r, dict)
               and r.get("relation") == relation
               and r.get("target_id") == target_id]
    if removed:
        kept = [r for r in confirmed if r not in removed]
        confirmed[:] = kept
    return removed


def compute_previous_origin(fm: dict, *, source_is_digest: bool,
                            relation: str, target_id: str) -> str:
    """Origin an edge held immediately before removal.

    Mirrors the graph read-path precedence in
    ``graph_projection._classify_origin`` so the removal receipt records the
    truthful prior class.
    """
    if find_authored_record(fm, relation, target_id) is not None:
        return "operator_authored"
    if source_is_digest and relation == "draws_from":
        return "digest_aggregation"
    if find_confirmed_record(fm, relation, target_id) is not None:
        return "proposal_promoted"
    return "legacy_or_unattributed"


def append_removed_record(fm: dict, *, source_id: str, relation: str,
                          target_id: str, removal_source: str, rationale: str,
                          previous_origin: str, now_iso: str,
                          prior_relationship_id: Optional[str] = None) -> str:
    """Append an (append-only) removal receipt.

    ``relationship_id`` reuses the prior authored record's id when present, else
    is minted from the removal source. The list is kept sorted by
    ``(removed_at, relationship_id)`` with a stable sort preserving append order
    on ties.
    """
    relationship_id = prior_relationship_id or mint_relationship_id(
        source_id, relation, target_id, removal_source)
    record = {
        "relationship_id": relationship_id,
        "relation": relation,
        "target_id": target_id,
        "removal_source": removal_source,
        "rationale": rationale,
        "removed_at": now_iso,
        "previous_origin": previous_origin,
    }
    removed = _removed_list(fm, create=True)
    removed.append(record)
    removed.sort(key=lambda item: (str(item.get("removed_at", "")),
                                   str(item.get("relationship_id", ""))))
    return relationship_id


def _current_input_ids(fm: dict) -> list[str]:
    """Union of current depends_on + draws_from targets (scalar-safe)."""
    ids: list[str] = []
    for field_name in _DEPENDENCY_INPUT_FIELDS:
        value = fm.get(field_name)
        if isinstance(value, str) and value:
            ids.append(value)
        elif isinstance(value, list):
            ids.extend(item for item in value if isinstance(item, str) and item)
    return sorted(dict.fromkeys(ids))


def recompute_graph_input_fingerprint(fm: dict, registry_data: dict) -> None:
    """Recompute (or prune) ``_llm_metadata.graph.input_fingerprint`` in place.

    Defensive: folds in only registry-present targets, so a repair-remove that
    leaves a dangling remaining target cannot raise. Prunes the field (and an
    emptied ``graph`` sub-map) only when the union of current canonical targets
    is empty.
    """
    from .analysis_docs import compute_graph_input_fingerprint
    from .tracking.registry import entry_from_dict

    unique = _current_input_ids(fm)
    llm_meta = fm.get("_llm_metadata")
    graph_meta = llm_meta.get("graph") if isinstance(llm_meta, dict) else None

    if not unique:
        if isinstance(graph_meta, dict):
            graph_meta.pop("input_fingerprint", None)
            if not graph_meta:
                llm_meta.pop("graph", None)
        return

    decks = registry_data.get("decks", {})
    entries = []
    for t in unique:
        row = decks.get(t)
        if not isinstance(row, dict):
            continue  # dangling / malformed row -> treat as unresolvable (defensive)
        try:
            entries.append(entry_from_dict(row))
        except (TypeError, ValueError, KeyError):
            continue  # partially-malformed registry row -> skip, never crash
    fingerprint = compute_graph_input_fingerprint(entries)

    if not isinstance(llm_meta, dict):
        fm["_llm_metadata"] = {}
        llm_meta = fm["_llm_metadata"]
    graph_meta = llm_meta.get("graph")
    if not isinstance(graph_meta, dict):
        llm_meta["graph"] = {}
        graph_meta = llm_meta["graph"]
    graph_meta["input_fingerprint"] = fingerprint
