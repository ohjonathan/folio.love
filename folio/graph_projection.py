"""In-memory directed multi-edge projection over canonical Folio state.

Folio v1.7.0 document graph operations rebuild this projection on every
invocation from ``registry.json`` + document frontmatter. Nothing is persisted.
No proposals, semantic-discovery state, document bodies, ``entities.json``, or
external corpora are read; no LLM calls are made.

The projection preserves parallel typed and reciprocal edges, classifies each
edge's origin and trust posture, precomputes per-edge features for traversal
eligibility, redacts cross-client targets to bare IDs, and surfaces malformed,
orphaned, and supersedes-cycle diagnostics.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .config import FolioConfig
from .links import _is_flagged
from .pipeline.enrich_data import RELATIONSHIP_FIELDS
from .tracking import registry as registry_mod

# Canonical relation order for deterministic rendering and tie-breaks. Sourced
# from the single-source-of-truth RELATIONSHIP_FIELDS to prevent drift.
RELATION_ORDER: tuple[str, ...] = RELATIONSHIP_FIELDS
_RELATION_RANK = {rel: i for i, rel in enumerate(RELATION_ORDER)}

# Module-local recognized-relations table. Note the runtime
# ``is_singular_relationship`` helper omits ``instantiates``; this table is
# authoritative for graph operations and treats both ``supersedes`` and
# ``instantiates`` as singular.
RECOGNIZED_RELATIONS: dict[str, dict] = {
    "depends_on": {"singular": False, "dependency": True},
    "draws_from": {"singular": False, "dependency": True},
    "impacts": {"singular": False, "dependency": False},
    "supersedes": {"singular": True, "dependency": False},
    "relates_to": {"singular": False, "dependency": False},
    "instantiates": {"singular": True, "dependency": False},
}
DEPENDENCY_RELATIONS: frozenset[str] = frozenset({"depends_on", "draws_from"})
_SINGULAR_RELATIONS: frozenset[str] = frozenset(
    r for r, meta in RECOGNIZED_RELATIONS.items() if meta["singular"]
)

_SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}

# Scope classes.
IN_SCOPE = "in_scope"
CROSS_ENGAGEMENT = "cross_engagement"
CROSS_CLIENT = "cross_client"
UNSCOPED = "unscoped"


@dataclass(frozen=True)
class NodeRecord:
    """A projected canonical document node.

    Cross-client nodes are materialized only as redacted stubs (id +
    ``scope_class``); no cross-client title/path/status/tags are read or stored.
    """

    id: str
    scope_class: str
    title: Optional[str] = None
    rel_path: Optional[str] = None
    type: Optional[str] = None
    subtype: Optional[str] = None
    client: Optional[str] = None
    engagement: Optional[str] = None
    authority: Optional[str] = None
    curation_level: Optional[str] = None
    review_status: Optional[str] = None
    review_flags: tuple[str, ...] = ()
    extraction_confidence: Optional[float] = None
    tags: tuple[str, ...] = ()
    is_digest: bool = False
    flagged: bool = False
    source_fingerprint: Optional[str] = None
    redacted: bool = False


@dataclass(frozen=True)
class EdgeRecord:
    """A projected directed canonical edge (stored source -> target)."""

    source_id: str
    target_id: str
    relation: str
    source_field: str
    stored_direction: str  # always "source_to_target"
    origin_class: str  # operator_authored | proposal_promoted | digest_aggregation | legacy_or_unattributed
    trust_posture: str  # ok | flagged_source | flagged_target | flagged_both
    rel_path: Optional[str]
    source_review_status: Optional[str]
    target_review_status: Optional[str]
    confirmation: Optional[dict]
    target_present: bool
    source_scope_class: str
    target_scope_class: str
    is_dependency_relation: bool
    source_is_digest: bool
    target_is_digest: bool
    source_flagged: bool
    target_flagged: bool
    authorship: Optional[dict] = None


@dataclass(frozen=True)
class Cycle:
    """A detected supersedes cycle, rotation-normalized to its smallest member."""

    members: tuple[str, ...]
    normalized: tuple[str, ...]
    representative: str


@dataclass(frozen=True)
class Projection:
    scope_client: str
    scope_engagement: str
    nodes: dict[str, NodeRecord]
    edges: tuple[EdgeRecord, ...]
    title_index: dict[str, tuple[str, ...]]
    all_registry_ids: frozenset[str]
    diagnostics: tuple[dict, ...]
    redaction_counts: dict[str, int]
    supersedes_cycles: tuple[Cycle, ...]
    registry_corrupt: bool = False
    canonical_graph_invalid: bool = False

    def out_edges(self, node_id: str) -> list[EdgeRecord]:
        return [e for e in self.edges if e.source_id == node_id]

    def in_edges(self, node_id: str) -> list[EdgeRecord]:
        return [e for e in self.edges if e.target_id == node_id]


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _as_str_tuple(value) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in value if isinstance(v, str) and v)
    if isinstance(value, str) and value:
        return (value,)
    return ()


def _scope_class(client: Optional[str], engagement: Optional[str], scope) -> str:
    if not engagement:
        return UNSCOPED
    if client == scope.client and engagement == scope.engagement:
        return IN_SCOPE
    if client == scope.client:
        return CROSS_ENGAGEMENT
    return CROSS_CLIENT


def _finding(code: str, severity: str, subject_id: str, detail: str, action: str) -> dict:
    return {
        "code": code,
        "severity": severity,
        "subject_id": subject_id,
        "detail": detail,
        "recommended_action": action,
    }


def _confirmation_index(fm: dict) -> dict[tuple[str, str], dict]:
    """Map ``(relation, target_id)`` -> receipt identity for confirmed relations.

    Reads only ``_llm_metadata.links.confirmed_relationships`` (confirmation
    receipts). Never reads pending proposal state.
    """
    index: dict[tuple[str, str], dict] = {}
    llm_meta = fm.get("_llm_metadata")
    if not isinstance(llm_meta, dict):
        return index
    links_meta = llm_meta.get("links")
    if not isinstance(links_meta, dict):
        return index
    confirmed = links_meta.get("confirmed_relationships")
    if not isinstance(confirmed, list):
        return index
    for record in confirmed:
        if not isinstance(record, dict):
            continue
        relation = record.get("relation")
        target_id = record.get("target_id")
        if not isinstance(relation, str) or not isinstance(target_id, str):
            continue
        # Identity fields only — exclude volatile confirmed_at/confirmation_source.
        index[(relation, target_id)] = {
            "proposal_id": record.get("proposal_id"),
            "relation": relation,
            "target_id": target_id,
            "producer": record.get("producer"),
            "basis_fingerprint": record.get("basis_fingerprint"),
        }
    return index


def _authorship_index(fm: dict) -> dict[tuple[str, str], dict]:
    """Map ``(relation, target_id)`` -> authorship-receipt identity.

    Reads only ``_llm_metadata.links.authored_relationships``. Retains identity
    fields only — excludes volatile ``authored_at`` and ``rationale`` (mirrors
    the confirmation-receipt privacy rule).
    """
    index: dict[tuple[str, str], dict] = {}
    llm_meta = fm.get("_llm_metadata")
    if not isinstance(llm_meta, dict):
        return index
    links_meta = llm_meta.get("links")
    if not isinstance(links_meta, dict):
        return index
    authored = links_meta.get("authored_relationships")
    if not isinstance(authored, list):
        return index
    for record in authored:
        if not isinstance(record, dict):
            continue
        relation = record.get("relation")
        target_id = record.get("target_id")
        if not isinstance(relation, str) or not isinstance(target_id, str):
            continue
        index[(relation, target_id)] = {
            "relationship_id": record.get("relationship_id"),
            "relation": relation,
            "target_id": target_id,
            "authoring_source": record.get("authoring_source"),
        }
    return index


def _derive_raw_edges(source_id: str, fm: dict) -> tuple[list[tuple[str, str]], list[dict]]:
    """Derive ``(relation, target_id)`` tuples from the six relation fields.

    Emits explicit diagnostics for malformed values instead of silently
    dropping them (unlike ``links.canonical_relationship_targets``). Duplicate
    targets within one exact ``(relation, target)`` are collapsed; parallel and
    reciprocal edges are preserved.
    """
    raw: list[tuple[str, str]] = []
    diagnostics: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for relation in RELATION_ORDER:
        if relation not in fm:
            continue
        value = fm.get(relation)
        singular = relation in _SINGULAR_RELATIONS

        if isinstance(value, str):
            items = [value] if value.strip() else []
            if not value.strip():
                diagnostics.append(
                    _finding(
                        "malformed_relation_field", "medium", source_id,
                        f"Empty '{relation}' relation value.",
                        f"Remove or populate the '{relation}' frontmatter field.",
                    )
                )
        elif isinstance(value, list):
            valid = [v for v in value if isinstance(v, str) and v.strip()]
            if len(valid) != len(value):
                diagnostics.append(
                    _finding(
                        "malformed_relation_item", "medium", source_id,
                        f"'{relation}' contains a non-string or empty list item.",
                        f"Ensure every '{relation}' entry is a non-empty document id string.",
                    )
                )
            if singular and len(valid) > 1:
                diagnostics.append(
                    _finding(
                        "singular_relation_multivalued", "medium", source_id,
                        f"Singular relation '{relation}' has {len(valid)} targets; excluded.",
                        f"'{relation}' is singular — keep at most one target.",
                    )
                )
                items = []
            else:
                items = valid
        else:
            diagnostics.append(
                _finding(
                    "malformed_relation_field", "medium", source_id,
                    f"'{relation}' is not a string or list.",
                    f"Set '{relation}' to a document id string or a list of ids.",
                )
            )
            items = []

        for target_id in items:
            if target_id == source_id:
                diagnostics.append(
                    _finding(
                        "self_referential_relation", "medium", source_id,
                        f"'{relation}' targets the document itself; excluded.",
                        "Remove the self-referential relationship.",
                    )
                )
                continue
            key = (relation, target_id)
            if key in seen:
                continue
            seen.add(key)
            raw.append((relation, target_id))

    return raw, diagnostics


def _fingerprint(entry, node_fields: dict, relations: list[tuple[str, str]], receipts: dict) -> str:
    """Deterministic source fingerprint.

    Uses registry ``source_hash`` when present; otherwise hashes enumerated node
    fields (sorted flags/tags), normalized canonical relations, and matching
    confirmation-receipt identity fields. Never includes paths, mtimes, receipt
    timestamps, versions, or other process-local values.
    """
    if entry.source_hash:
        return f"sha256:{entry.source_hash}"
    payload = {
        "node": {
            "id": node_fields["id"],
            "title": node_fields["title"],
            "type": node_fields["type"],
            "subtype": node_fields["subtype"],
            "client": node_fields["client"],
            "engagement": node_fields["engagement"],
            "authority": node_fields["authority"],
            "curation_level": node_fields["curation_level"],
            "review_status": node_fields["review_status"],
            "review_flags": sorted(node_fields["review_flags"]),
            "extraction_confidence": node_fields["extraction_confidence"],
            "tags": sorted(node_fields["tags"]),
        },
        "relations": sorted([[rel, tgt] for rel, tgt in relations]),
        "receipts": sorted(
            [
                [
                    r.get("proposal_id"), r.get("relation"), r.get("target_id"),
                    r.get("producer"), r.get("basis_fingerprint"),
                ]
                for r in receipts.values()
            ]
        ),
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    return f"sha256:{digest}"


def _classify_origin(source_is_digest: bool, relation: str, authorship: dict,
                     receipts: dict, target_id: str):
    """Return ``(origin_class, authorship_or_None, confirmation_or_None)``.

    Precedence (spec §9.2):

    1. matching direct-authorship receipt      -> operator_authored
    2. else automatically generated digest
       ``draws_from`` edge                       -> digest_aggregation
    3. else matching proposal-confirmation
       receipt                                   -> proposal_promoted
    4. else                                      -> legacy_or_unattributed

    Authorship OUTRANKS digest: a digest-subtype document whose ``draws_from``
    was explicitly supplied at init (and thus carries an authorship receipt)
    stays ``operator_authored``; edges auto-written by ``folio digest`` (no
    receipt) stay ``digest_aggregation``. Any matching confirmation identity is
    still exposed separately (never suppressed).
    """
    authored = authorship.get((relation, target_id))
    confirmed = receipts.get((relation, target_id))
    if authored is not None:
        return "operator_authored", authored, confirmed
    if source_is_digest and relation == "draws_from":
        return "digest_aggregation", None, confirmed
    if confirmed is not None:
        return "proposal_promoted", None, confirmed
    return "legacy_or_unattributed", None, None


def _trust_posture(source_flagged: bool, target_flagged: bool) -> str:
    if source_flagged and target_flagged:
        return "flagged_both"
    if source_flagged:
        return "flagged_source"
    if target_flagged:
        return "flagged_target"
    return "ok"


def detect_supersedes_cycles(
    supersedes_edges: list[tuple[str, str]], in_scope_ids: set[str]
) -> list[Cycle]:
    """Detect cycles in the in-scope ``supersedes`` relation via DFS.

    ``supersedes`` is singular per document, so the adjacency is a partial
    function; still, we guard against arbitrary cycle lengths with a visited
    set. Each cycle is rotation-normalized to start at its lexicographically
    smallest member.
    """
    adjacency: dict[str, str] = {}
    for src, tgt in supersedes_edges:
        if src in in_scope_ids and tgt in in_scope_ids:
            adjacency.setdefault(src, tgt)

    cycles: list[Cycle] = []
    seen_signatures: set[frozenset[str]] = set()
    for start in sorted(adjacency):
        path: list[str] = []
        node = start
        local_seen: set[str] = set()
        while node in adjacency and node not in local_seen:
            local_seen.add(node)
            path.append(node)
            node = adjacency[node]
        if node in path:
            # Found a cycle; extract the loop from the first occurrence of `node`.
            loop = path[path.index(node):]
            signature = frozenset(loop)
            if signature in seen_signatures:
                continue
            seen_signatures.add(signature)
            rep = min(loop)
            start_idx = loop.index(rep)
            normalized = tuple(loop[start_idx:] + loop[:start_idx])
            cycles.append(
                Cycle(members=tuple(sorted(loop)), normalized=normalized, representative=rep)
            )
    cycles.sort(key=lambda c: c.representative)
    return cycles


# --------------------------------------------------------------------------- #
# Builder
# --------------------------------------------------------------------------- #

def build_projection(config: FolioConfig, registry_data: dict, scope) -> Projection:
    """Build the in-memory projection for ``scope`` (a ResolvedScope).

    Read-only over registry + frontmatter. Cross-client sources are never read;
    cross-client targets are redacted to bare IDs.
    """
    library_root = config.library_root.resolve()
    decks = registry_data.get("decks", {})
    all_ids = frozenset(decks.keys())

    if registry_data.get("_corrupt"):
        return Projection(
            scope_client=scope.client, scope_engagement=scope.engagement,
            nodes={}, edges=(), title_index={}, all_registry_ids=all_ids,
            diagnostics=(), redaction_counts={}, supersedes_cycles=(),
            registry_corrupt=True,
        )

    # A registry that loads but whose deck rows are not all mappings is a
    # structural (canonical-graph) invalidity, distinct from an unreadable
    # registry.json (registry_corrupt) and from recoverable per-edge diagnostics.
    if any(not isinstance(v, dict) for v in decks.values()):
        return Projection(
            scope_client=scope.client, scope_engagement=scope.engagement,
            nodes={}, edges=(), title_index={}, all_registry_ids=all_ids,
            diagnostics=(), redaction_counts={}, supersedes_cycles=(),
            canonical_graph_invalid=True,
        )

    # 1. Load registry entries. A row that is a mapping but missing required
    #    RegistryEntry fields is a structural (canonical-graph) invalidity, not a
    #    crash.
    entries: dict[str, object] = {}
    registry_scope_class: dict[str, str] = {}
    for entry_data in decks.values():
        try:
            entry = registry_mod.entry_from_dict(entry_data)
        except TypeError:
            return Projection(
                scope_client=scope.client, scope_engagement=scope.engagement,
                nodes={}, edges=(), title_index={}, all_registry_ids=all_ids,
                diagnostics=(), redaction_counts={}, supersedes_cycles=(),
                canonical_graph_invalid=True,
            )
        if not entry.id:
            continue
        entries[entry.id] = entry
        registry_scope_class[entry.id] = _scope_class(entry.client, entry.engagement, scope)

    # Final scope class per node — frontmatter is authoritative for client /
    # engagement (registry can be stale, spec §6.1); the effective class is the
    # most restrictive of the registry and frontmatter classifications so a
    # document that is cross-client by EITHER source is redacted.
    scope_class_by_id: dict[str, str] = {}

    nodes: dict[str, NodeRecord] = {}
    title_index_build: dict[str, list[str]] = {}
    diagnostics: list[dict] = []
    redaction_counts: dict[str, int] = {"cross_client_targets": 0}
    all_supersedes: list[tuple[str, str]] = []

    # 2. Materialize node records for non-cross-client entries (read frontmatter
    #    once each). Cross-client entries become redacted stubs (no fm read).
    node_frontmatter: dict[str, dict] = {}
    node_raw_edges: dict[str, list[tuple[str, str]]] = {}
    node_receipts: dict[str, dict] = {}
    node_authorship: dict[str, dict] = {}

    for node_id in sorted(entries):
        entry = entries[node_id]
        # A registry-declared cross-client entry is redacted without reading its
        # frontmatter (no disclosure).
        if registry_scope_class[node_id] == CROSS_CLIENT:
            scope_class_by_id[node_id] = CROSS_CLIENT
            nodes[node_id] = NodeRecord(id=node_id, scope_class=CROSS_CLIENT, redacted=True)
            continue

        fm = registry_mod._read_frontmatter(library_root / entry.markdown_path)
        if not isinstance(fm, dict):
            fm = {}
            diagnostics.append(
                _finding(
                    "unreadable_frontmatter", "medium", node_id,
                    "Document frontmatter could not be read; node fields fall back to the registry.",
                    "Repair the document's YAML frontmatter.",
                )
            )

        # Frontmatter-authoritative client/engagement (spec §6.1). If frontmatter
        # reveals the document is actually cross-client, redact it to a stub even
        # though the registry did not flag it.
        auth_client = fm.get("client") if isinstance(fm.get("client"), str) else entry.client
        auth_engagement = (
            fm.get("engagement") if isinstance(fm.get("engagement"), str) else entry.engagement
        )
        sclass = _scope_class(auth_client, auth_engagement, scope)
        if sclass == CROSS_CLIENT:
            scope_class_by_id[node_id] = CROSS_CLIENT
            nodes[node_id] = NodeRecord(id=node_id, scope_class=CROSS_CLIENT, redacted=True)
            continue
        scope_class_by_id[node_id] = sclass
        node_frontmatter[node_id] = fm

        title = fm.get("title") if isinstance(fm.get("title"), str) else entry.title
        review_status = fm.get("review_status", entry.review_status)
        review_flags = _as_str_tuple(fm.get("review_flags", entry.review_flags))
        tags = _as_str_tuple(fm.get("tags"))
        subtype = fm.get("subtype", entry.subtype)
        node_type = fm.get("type", entry.type)
        authority = fm.get("authority", entry.authority)
        curation_level = fm.get("curation_level", entry.curation_level)
        confidence = fm.get("extraction_confidence", entry.extraction_confidence)
        is_digest = subtype == "digest"
        flagged = _is_flagged(review_status)

        raw_edges, edge_diags = _derive_raw_edges(node_id, fm)
        diagnostics.extend(edge_diags)
        node_raw_edges[node_id] = raw_edges
        receipts = _confirmation_index(fm)
        node_receipts[node_id] = receipts
        node_authorship[node_id] = _authorship_index(fm)

        for rel, tgt in raw_edges:
            if rel == "supersedes":
                all_supersedes.append((node_id, tgt))

        node_fields = {
            "id": node_id, "title": title, "type": node_type, "subtype": subtype,
            "client": auth_client, "engagement": auth_engagement,
            "authority": authority, "curation_level": curation_level,
            "review_status": review_status, "review_flags": review_flags,
            "extraction_confidence": confidence, "tags": tags,
        }
        fingerprint = _fingerprint(entry, node_fields, raw_edges, receipts)

        nodes[node_id] = NodeRecord(
            id=node_id, scope_class=sclass, title=title, rel_path=entry.markdown_path,
            type=node_type, subtype=subtype, client=auth_client, engagement=auth_engagement,
            authority=authority, curation_level=curation_level, review_status=review_status,
            review_flags=review_flags, extraction_confidence=confidence, tags=tags,
            is_digest=is_digest, flagged=flagged, source_fingerprint=fingerprint,
        )
        if sclass == IN_SCOPE and isinstance(title, str) and title:
            key = _title_key(title)
            title_index_build.setdefault(key, []).append(node_id)

    # 3. Build edge records from non-cross-client sources.
    edges: list[EdgeRecord] = []
    for source_id in sorted(node_raw_edges):
        source_node = nodes[source_id]
        receipts = node_receipts[source_id]
        authorship = node_authorship[source_id]
        for relation, target_id in node_raw_edges[source_id]:
            target_present = target_id in all_ids
            target_sclass = scope_class_by_id.get(target_id, "absent")
            target_node = nodes.get(target_id)

            if not target_present:
                diagnostics.append(
                    _finding(
                        "orphaned_canonical_relation", "high", source_id,
                        f"{relation} targets missing document '{target_id}'",
                        "Remove or repair the canonical relationship target.",
                    )
                )

            if target_sclass == CROSS_CLIENT:
                redaction_counts["cross_client_targets"] += 1
                target_flagged = False
                target_review_status = None
                target_is_digest = False
            elif target_node is not None:
                target_flagged = target_node.flagged
                target_review_status = target_node.review_status
                target_is_digest = target_node.is_digest
            else:
                target_flagged = False
                target_review_status = None
                target_is_digest = False

            origin, authored, confirmation = _classify_origin(
                source_node.is_digest, relation, authorship, receipts, target_id
            )
            trust = _trust_posture(source_node.flagged, target_flagged)

            edges.append(
                EdgeRecord(
                    source_id=source_id, target_id=target_id, relation=relation,
                    source_field=relation, stored_direction="source_to_target",
                    origin_class=origin, trust_posture=trust,
                    rel_path=source_node.rel_path,
                    source_review_status=source_node.review_status,
                    target_review_status=target_review_status,
                    confirmation=confirmation, target_present=target_present,
                    source_scope_class=source_node.scope_class,
                    target_scope_class=target_sclass,
                    is_dependency_relation=relation in DEPENDENCY_RELATIONS,
                    source_is_digest=source_node.is_digest,
                    target_is_digest=target_is_digest,
                    source_flagged=source_node.flagged, target_flagged=target_flagged,
                    authorship=authored,
                )
            )

    edges.sort(key=lambda e: (e.source_id, _RELATION_RANK.get(e.relation, 99), e.target_id))

    # 4. Supersedes-cycle diagnostics (in-scope only).
    in_scope_ids = {nid for nid, sc in scope_class_by_id.items() if sc == IN_SCOPE}
    cycles = detect_supersedes_cycles(all_supersedes, in_scope_ids)
    for cyc in cycles:
        chain = " -> ".join(list(cyc.normalized) + [cyc.normalized[0]])
        diagnostics.append(
            _finding(
                "supersedes_cycle", "high", cyc.representative,
                f"supersedes cycle detected: {chain}",
                "Break the supersedes cycle; a document cannot transitively supersede itself.",
            )
        )

    diagnostics.sort(
        key=lambda d: (_SEVERITY_RANK.get(d["severity"], 9), d["code"], d["subject_id"])
    )

    title_index = {k: tuple(sorted(v)) for k, v in sorted(title_index_build.items())}

    return Projection(
        scope_client=scope.client, scope_engagement=scope.engagement,
        nodes=nodes, edges=tuple(edges), title_index=title_index,
        all_registry_ids=all_ids, diagnostics=tuple(diagnostics),
        redaction_counts=redaction_counts, supersedes_cycles=tuple(cycles),
    )


def _title_key(title: str) -> str:
    """Unicode-NFC + casefold exact-title key for seed resolution."""
    import unicodedata

    return unicodedata.normalize("NFC", title).casefold()
