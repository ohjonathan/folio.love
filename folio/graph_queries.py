"""Query-time graph operations: explain / path / affected.

Read-only over the in-memory projection built by ``graph_projection``. Produces
a deterministic, byte-identical graph-envelope (schema 1.0) JSON payload and a
bounded human rendering. Writes nothing.
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass
from typing import Optional

from .config import FolioConfig
from .graph_projection import (
    CROSS_CLIENT,
    CROSS_ENGAGEMENT,
    DEPENDENCY_RELATIONS,
    IN_SCOPE,
    UNSCOPED,
    RELATION_ORDER,
    _RELATION_RANK,
    _title_key,
    build_projection,
)
from .graph_scope import ResolvedScope, ScopeRefusal, resolve_scope
from .tracking import registry as registry_mod

SCHEMA_VERSION = "1.1"

# Bounds (defaults and hard maxima).
DEPTH_DEFAULT, DEPTH_MAX = 3, 8
LIMIT_DEFAULT, LIMIT_MAX = 50, 500
HUB_DEFAULT, HUB_MIN, HUB_MAX = 50, 1, 500
ALT_PATH_CAP = 500
HUMAN_MAX_CHARS = 12000
CANDIDATE_CAP = 50

# Single-reason precedence for exclusion counting (no double-counting). A node
# excluded for several reasons is tallied under exactly one, highest-precedence
# reason. Digest/aggregation dominates flagged (matching the Tier-4 oracle's
# `excluded_digest` treatment of the flagged digest node).
_EXCLUSION_PRECEDENCE = (
    "cross_client", "orphaned_target", "unscoped",
    "digest_aggregation", "digest_node", "cross_engagement", "flagged_transit",
)
_REASON_TO_COUNTER = {
    "cross_client": "cross_client_excluded",
    "digest_aggregation": "aggregation_excluded",
    "digest_node": "aggregation_excluded",
    "cross_engagement": "cross_engagement_excluded",
    "flagged_transit": "flagged_excluded",
}


def _primary_exclusion_reason(reasons) -> Optional[str]:
    for r in _EXCLUSION_PRECEDENCE:
        if r in reasons:
            return r
    return None


@dataclass
class QueryResult:
    envelope: dict
    human_text: str
    exit_code: int
    is_error: bool


# --------------------------------------------------------------------------- #
# Envelope
# --------------------------------------------------------------------------- #

def _empty_exclusions() -> dict:
    return {
        "aggregation_excluded": 0,
        "cross_client_excluded": 0,
        "cross_engagement_excluded": 0,
        "flagged_excluded": 0,
        "hub_suppressed": 0,
        "out_of_scope_endpoints": 0,
    }


def _bounds(*, limit=None, max_depth=None, hub_threshold=None) -> dict:
    return {
        "alternate_path_cap": ALT_PATH_CAP,
        "hub_threshold": hub_threshold,
        "limit": limit,
        "max_depth": max_depth,
    }


def _diagnostics_block(cycles=None, malformed=None, orphans=None, truncation=None, warnings=None) -> dict:
    return {
        "cycles": cycles or [],
        "malformed_edges": malformed or [],
        "orphans": orphans or [],
        "truncation": truncation,
        "warnings": warnings or [],
    }


def _envelope(command, ok, scope, *, trust_override, aggregation_override,
              exclusions, bounds, diagnostics, result, error) -> dict:
    """Assemble the graph-envelope in the normative fixed key order."""
    return {
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "ok": ok,
        "scope": scope,
        "trust_override_active": trust_override,
        "aggregation_override_active": aggregation_override,
        "exclusions": exclusions,
        "bounds": bounds,
        "diagnostics": diagnostics,
        "result": result,
        "error": error,
    }


def _error_result(command, code, message, candidates, *, scope=None, bounds=None,
                  trust_override=False, aggregation_override=False, diagnostics=None,
                  exclusions=None) -> QueryResult:
    envelope = _envelope(
        command, False, scope,
        trust_override=trust_override, aggregation_override=aggregation_override,
        exclusions=exclusions or _empty_exclusions(), bounds=bounds or _bounds(),
        diagnostics=diagnostics or _diagnostics_block(),
        result=None,
        error={"code": code, "message": message, "candidates": list(candidates)},
    )
    human = f"✗ {code}: {message}"
    if candidates:
        human += "\n  Candidates: " + ", ".join(candidates)
    return QueryResult(envelope=envelope, human_text=human, exit_code=1, is_error=True)


# --------------------------------------------------------------------------- #
# Shared setup: registry -> scope -> projection
# --------------------------------------------------------------------------- #

def _prepare(config, command, scope_arg):
    """Load registry, resolve scope, build projection.

    Returns ``(projection, None)`` on success or ``(None, QueryResult)`` on a
    scope/registry error.
    """
    library_root = config.library_root.resolve()
    registry_path = library_root / "registry.json"
    # A missing OR unparseable registry.json is registry_corrupt (spec §10). A
    # missing file would otherwise load as an empty registry and mis-surface as
    # scope_not_found.
    if not registry_path.exists():
        return None, _error_result(
            command, "registry_corrupt",
            "registry.json is missing; cannot build the graph projection.",
            [],
        )
    registry_data = registry_mod.load_registry(registry_path)
    if registry_data.get("_corrupt"):
        return None, _error_result(
            command, "registry_corrupt",
            "registry.json is malformed; cannot build the graph projection.",
            [],
        )
    # Structural pre-check before scope resolution (which also enumerates rows):
    # a row that is not a mapping, or that cannot construct a RegistryEntry, is a
    # canonical-graph invalidity rather than an unhandled crash.
    for row in registry_data.get("decks", {}).values():
        if not isinstance(row, dict):
            return None, _error_result(
                command, "canonical_graph_invalid",
                "registry deck rows are structurally invalid; cannot build the graph projection.",
                [],
            )
        try:
            registry_mod.entry_from_dict(row)
        except TypeError:
            return None, _error_result(
                command, "canonical_graph_invalid",
                "registry deck rows are missing required fields; cannot build the graph projection.",
                [],
            )
    scope = resolve_scope(registry_data, config, scope_arg=scope_arg)
    if isinstance(scope, ScopeRefusal):
        return None, _error_result(
            command, scope.code, scope.message, scope.candidates,
        )
    projection = build_projection(config, registry_data, scope)
    if projection.registry_corrupt:
        return None, _error_result(
            command, "registry_corrupt",
            "registry.json is missing or malformed; cannot build the graph projection.",
            [],
        )
    if projection.canonical_graph_invalid:
        return None, _error_result(
            command, "canonical_graph_invalid",
            "registry deck rows are structurally invalid; cannot build the graph projection.",
            [], scope=_scope_str(projection),
        )
    return projection, None


def _scope_str(projection) -> str:
    return f"{projection.scope_client}/{projection.scope_engagement}"


# --------------------------------------------------------------------------- #
# Seed resolution
# --------------------------------------------------------------------------- #

def _resolve_seed(projection, raw: str):
    """Resolve a seed to a node id.

    Returns ``("resolved", node_id)`` | ``("endpoint_out_of_scope", None)``
    (valid id, not in active scope) | ``("seed_not_found", [])`` |
    ``("ambiguous_title", sorted_candidates)``.
    """
    if raw in projection.all_registry_ids:
        return ("resolved", raw)
    candidates = list(projection.title_index.get(_title_key(raw), ()))
    if len(candidates) == 1:
        return ("resolved", candidates[0])
    if not candidates:
        return ("seed_not_found", [])
    # Sorted ascending by full document id, bounded for actionability.
    return ("ambiguous_title", sorted(candidates)[:CANDIDATE_CAP])


def _admissible(projection, node_id, *, cross_engagement: bool) -> bool:
    """Whether a resolved node is admissible as a query endpoint/seed."""
    node = projection.nodes.get(node_id)
    if node is None:
        return False
    if node.scope_class == IN_SCOPE:
        return True
    if node.scope_class == CROSS_ENGAGEMENT and cross_engagement:
        return True
    return False


# --------------------------------------------------------------------------- #
# Traversal eligibility
# --------------------------------------------------------------------------- #

def _transit_reasons(edge, entered_id, projection, *, seed_ids, include_flagged,
                     include_aggregation, cross_engagement) -> list[str]:
    """Exclusion reasons for traversing ``edge`` and entering ``entered_id``.

    Empty list == eligible. Seed/endpoint nodes are exempt from the flagged
    exclusion (flagged seeds are allowed).
    """
    reasons: list[str] = []
    if edge.source_scope_class == CROSS_CLIENT or edge.target_scope_class == CROSS_CLIENT:
        reasons.append("cross_client")
    if not edge.target_present:
        reasons.append("orphaned_target")
    entered = projection.nodes.get(entered_id)
    is_endpoint = entered_id in seed_ids
    if entered is not None:
        if entered.scope_class == UNSCOPED and not is_endpoint:
            reasons.append("unscoped")
        if entered.scope_class == CROSS_ENGAGEMENT and not cross_engagement:
            reasons.append("cross_engagement")
        # Digest, unscoped, and flagged exclusions apply to TRANSIT only; an
        # explicitly-requested endpoint/seed is never filtered as transit
        # (mirrors the oracle's `if t != b` terminal exemption).
        if entered.is_digest and not is_endpoint and not include_aggregation:
            reasons.append("digest_node")
        if entered.flagged and not is_endpoint and not include_flagged:
            reasons.append("flagged_transit")
    if edge.origin_class == "digest_aggregation" and not include_aggregation:
        reasons.append("digest_aggregation")
    return reasons


# --------------------------------------------------------------------------- #
# Views
# --------------------------------------------------------------------------- #

def _node_view(node) -> dict:
    if node.scope_class == CROSS_CLIENT:
        return {"id": node.id, "scope_class": CROSS_CLIENT, "redacted": True}
    return {
        "id": node.id,
        "title": node.title,
        "type": node.type,
        "subtype": node.subtype,
        "client": node.client,
        "engagement": node.engagement,
        "authority": node.authority,
        "curation_level": node.curation_level,
        "review_status": node.review_status,
        "review_flags": list(node.review_flags),
        "extraction_confidence": node.extraction_confidence,
        "tags": list(node.tags),
        "scope_class": node.scope_class,
        "flagged": node.flagged,
        "is_digest": node.is_digest,
        "relative_source_path": node.rel_path,
        "source_fingerprint": node.source_fingerprint,
    }


def _edge_badges(edge, other_node) -> list[str]:
    badges = []
    if edge.origin_class == "operator_authored":
        badges.append("authored")
    if edge.origin_class == "digest_aggregation" or edge.source_is_digest or edge.target_is_digest:
        badges.append("digest")
    if edge.trust_posture != "ok":
        badges.append("flagged")
    if edge.target_scope_class == CROSS_ENGAGEMENT or edge.source_scope_class == CROSS_ENGAGEMENT:
        badges.append("cross_engagement")
    if edge.target_scope_class == CROSS_CLIENT or edge.source_scope_class == CROSS_CLIENT:
        badges.append("cross_client")
    if not edge.target_present:
        badges.append("orphaned")
    return sorted(set(badges))


def _edge_view(edge, projection, direction, *, include_flagged) -> dict:
    other_id = edge.target_id if direction == "outgoing" else edge.source_id
    other_node = projection.nodes.get(other_id)
    other_title = None
    if other_node is not None and other_node.scope_class != CROSS_CLIENT:
        other_title = other_node.title
    entered_id = other_id
    reasons = _transit_reasons(
        edge, entered_id, projection, seed_ids=set(),
        include_flagged=include_flagged, include_aggregation=False, cross_engagement=False,
    )
    return {
        "relation": edge.relation,
        "direction": direction,
        "stored_direction": edge.stored_direction,
        "other_id": other_id,
        "other_title": other_title,
        "origin_class": edge.origin_class,
        "confirmation": edge.confirmation,
        "authorship": edge.authorship,
        "source_field": edge.source_field,
        "relative_source_path": edge.rel_path,
        "trust_posture": edge.trust_posture,
        "is_dependency_relation": edge.is_dependency_relation,
        "traversal_eligible": edge.is_dependency_relation and not reasons,
        "exclusion_reasons": reasons,
        "badges": _edge_badges(edge, other_node),
    }


def _cycle_views(projection) -> list[dict]:
    return [
        {"kind": "supersedes", "members": list(c.members), "normalized": list(c.normalized),
         "representative": c.representative}
        for c in projection.supersedes_cycles
    ]


# --------------------------------------------------------------------------- #
# explain
# --------------------------------------------------------------------------- #

def explain(config: FolioConfig, seed: str, *, scope_arg: Optional[str] = None,
            include_flagged: bool = False, limit: Optional[int] = None) -> QueryResult:
    command = "graph explain"
    limit = LIMIT_DEFAULT if limit is None else min(limit, LIMIT_MAX)
    projection, err = _prepare(config, command, scope_arg)
    if err is not None:
        return err

    status, value = _resolve_seed(projection, seed)
    if status == "seed_not_found":
        return _error_result(command, "seed_not_found",
                             f"No document matches '{seed}' in scope {_scope_str(projection)}.",
                             [], scope=_scope_str(projection))
    if status == "ambiguous_title":
        return _error_result(command, "ambiguous_title",
                             f"Title '{seed}' matches multiple documents; specify an exact id.",
                             value, scope=_scope_str(projection))
    node_id = value
    if not _admissible(projection, node_id, cross_engagement=False):
        return _error_result(command, "endpoint_out_of_scope",
                             f"Document '{node_id}' is not in the active scope {_scope_str(projection)}.",
                             [], scope=_scope_str(projection))

    node = projection.nodes[node_id]
    out_views = sorted(
        (_edge_view(e, projection, "outgoing", include_flagged=include_flagged)
         for e in projection.out_edges(node_id)),
        key=lambda v: (_RELATION_RANK.get(v["relation"], 99), v["other_id"]),
    )
    in_views = sorted(
        (_edge_view(e, projection, "incoming", include_flagged=include_flagged)
         for e in projection.in_edges(node_id)),
        key=lambda v: (_RELATION_RANK.get(v["relation"], 99), v["other_id"]),
    )

    total = len(out_views) + len(in_views)

    # Exclusion tally over the FULL edge set (before any display truncation),
    # deduped so a node reached via parallel typed edges is counted once.
    exclusions = _empty_exclusions()
    excluded_primary: dict[str, str] = {}
    for v in out_views + in_views:
        primary = _primary_exclusion_reason(v["exclusion_reasons"])
        if not primary:
            continue
        prev = excluded_primary.get(v["other_id"])
        if prev is None or _EXCLUSION_PRECEDENCE.index(primary) < _EXCLUSION_PRECEDENCE.index(prev):
            excluded_primary[v["other_id"]] = primary
    for primary in excluded_primary.values():
        counter = _REASON_TO_COUNTER.get(primary)
        if counter:
            exclusions[counter] += 1

    combined = out_views + in_views
    truncation = None
    if total > limit:
        combined = combined[:limit]
        truncation = {"emitted": len(combined), "total": total, "limit_applied": limit}
        out_views = [v for v in combined if v["direction"] == "outgoing"]
        in_views = [v for v in combined if v["direction"] == "incoming"]

    node_diag = [d for d in projection.diagnostics if d.get("subject_id") == node_id]
    orphans = [d for d in node_diag if d["code"] == "orphaned_canonical_relation"]
    malformed = [d for d in node_diag if d["code"].startswith(("malformed_", "singular_", "self_"))]
    warnings = [d for d in node_diag if d["code"] == "unreadable_frontmatter"]
    node_cycles = [c for c in _cycle_views(projection) if node_id in c["members"]]

    result = {
        "node": _node_view(node),
        "outgoing": out_views,
        "incoming": in_views,
        "emitted_edges": len(out_views) + len(in_views),
        "total_edges": total,
    }
    envelope = _envelope(
        command, True, _scope_str(projection),
        trust_override=include_flagged, aggregation_override=False,
        exclusions=exclusions, bounds=_bounds(limit=limit),
        diagnostics=_diagnostics_block(cycles=node_cycles, malformed=malformed,
                                       orphans=orphans, truncation=truncation, warnings=warnings),
        result=result, error=None,
    )
    return QueryResult(envelope=envelope, human_text=_render_explain(result, envelope),
                       exit_code=0, is_error=False)


# --------------------------------------------------------------------------- #
# path enumeration
# --------------------------------------------------------------------------- #

def _selected_relations(relations) -> list[str]:
    if not relations:
        return [r for r in RELATION_ORDER if r in DEPENDENCY_RELATIONS]
    chosen = [r for r in RELATION_ORDER if r in DEPENDENCY_RELATIONS and r in set(relations)]
    return chosen or [r for r in RELATION_ORDER if r in DEPENDENCY_RELATIONS]


def _eligible_out_neighbors(projection, node_id, relset, *, seed_ids, include_flagged,
                            include_aggregation, cross_engagement):
    """Distinct eligible dependency out-neighbors of ``node_id`` in the forward
    (traversal) direction, after relation/scope/flagged/aggregation filtering."""
    out = []
    seen = set()
    for e in projection.out_edges(node_id):
        if e.relation not in relset or not e.is_dependency_relation:
            continue
        if e.target_id in seen:
            continue
        if _transit_reasons(e, e.target_id, projection, seed_ids=seed_ids,
                            include_flagged=include_flagged,
                            include_aggregation=include_aggregation,
                            cross_engagement=cross_engagement):
            continue
        seen.add(e.target_id)
        out.append(e.target_id)
    return out


def _enumerate_paths(projection, a, b, relations, *, max_depth, seed_ids,
                     include_flagged, include_aggregation, cross_engagement, cap=ALT_PATH_CAP,
                     no_expand_hubs=frozenset(), no_enter_hubs=frozenset()):
    """Simple directed dependency paths a -> ... -> b within ``max_depth`` hops.

    Each path is a list of ``(node_id, relation_into_node)`` steps; the first is
    ``(a, None)``. Returns ``(paths, truncated, entered_hubs)``.

    Hub suppression (both measured in the *traversal* direction, endpoints exempt):
    - ``no_expand_hubs`` (path): a non-endpoint node in this set is entered but its
      onward out-edges are NOT expanded — paths cannot continue through it.
    - ``no_enter_hubs`` (affected representative/alternate): a non-endpoint node in
      this set is NOT entered at all — the forward path may not route through a
      reverse-hub the affected search refused to expand.
    """
    relset = set(relations)
    paths: list[list[tuple[str, Optional[str]]]] = []
    entered_hubs: set[str] = set()
    truncated = False

    if a == b:
        return [[(a, None)]], False, entered_hubs

    out_by_node: dict[str, list] = {}
    for e in projection.edges:
        if e.relation in relset and e.is_dependency_relation:
            out_by_node.setdefault(e.source_id, []).append(e)
    for lst in out_by_node.values():
        lst.sort(key=lambda e: (_RELATION_RANK.get(e.relation, 99), e.target_id))

    def dfs(node, node_trail, step_trail):
        nonlocal truncated
        if len(paths) >= cap:
            truncated = True
            return
        # Forward hub: enter but do not expand (unless this node is an endpoint).
        if node in no_expand_hubs and node != a and node != b:
            entered_hubs.add(node)
            return
        if (len(step_trail) - 1) >= max_depth:
            return
        for e in out_by_node.get(node, ()):
            t = e.target_id
            if t in node_trail:
                continue
            # Reverse hub: never route through a suppressed hub as a non-endpoint.
            if t in no_enter_hubs and t != b:
                continue
            if _transit_reasons(e, t, projection, seed_ids=seed_ids,
                                include_flagged=include_flagged,
                                include_aggregation=include_aggregation,
                                cross_engagement=cross_engagement):
                continue
            new_steps = step_trail + [(t, e.relation)]
            if t == b:
                if len(paths) < cap:
                    paths.append(new_steps)
                else:
                    truncated = True
                continue
            dfs(t, node_trail + [t], new_steps)

    dfs(a, [a], [(a, None)])
    return paths, truncated, entered_hubs


def _path_hop_key(path) -> tuple:
    return tuple((node_id, _RELATION_RANK.get(rel, -1)) for node_id, rel in path)


def _path_view(path) -> dict:
    return {
        "length": len(path) - 1,
        "hops": [{"id": nid, "relation": rel} for nid, rel in path],
        "node_ids": [nid for nid, _rel in path],
    }


# --------------------------------------------------------------------------- #
# path
# --------------------------------------------------------------------------- #

def path(config: FolioConfig, source: str, target: str, *, scope_arg=None, relations=None,
         max_depth=None, hub_threshold=None, include_flagged=False, include_aggregation=False,
         cross_engagement=False) -> QueryResult:
    command = "graph path"
    max_depth = DEPTH_DEFAULT if max_depth is None else min(max_depth, DEPTH_MAX)
    hub_threshold = HUB_DEFAULT if hub_threshold is None else min(max(hub_threshold, HUB_MIN), HUB_MAX)
    projection, err = _prepare(config, command, scope_arg)
    if err is not None:
        return err
    relset = _selected_relations(relations)

    resolved = {}
    for role, raw in (("source", source), ("target", target)):
        status, value = _resolve_seed(projection, raw)
        if status == "seed_not_found":
            return _error_result(command, "seed_not_found",
                                 f"No document matches '{raw}' ({role}) in scope {_scope_str(projection)}.",
                                 [], scope=_scope_str(projection))
        if status == "ambiguous_title":
            return _error_result(command, "ambiguous_title",
                                 f"Title '{raw}' ({role}) matches multiple documents; specify an exact id.",
                                 value, scope=_scope_str(projection))
        resolved[role] = value

    # Endpoint-scope gate — BEFORE any traversal.
    oos = [nid for nid in (resolved["source"], resolved["target"])
           if not _admissible(projection, nid, cross_engagement=cross_engagement)]
    if oos:
        exclusions = _empty_exclusions()
        exclusions["out_of_scope_endpoints"] = len(oos)
        return _error_result(
            command, "endpoint_out_of_scope",
            f"Endpoint(s) {sorted(oos)} are not in the active scope {_scope_str(projection)}.",
            [], scope=_scope_str(projection),
            bounds=_bounds(limit=None, max_depth=max_depth, hub_threshold=hub_threshold),
            diagnostics=_diagnostics_block(cycles=_cycle_views(projection)),
            exclusions=exclusions,
        )

    src, tgt = resolved["source"], resolved["target"]
    seed_ids = {src, tgt}
    ov = dict(seed_ids=seed_ids, include_flagged=include_flagged,
              include_aggregation=include_aggregation, cross_engagement=cross_engagement)

    # Forward hubs: a non-endpoint node whose eligible out-degree (measured in the
    # traversal direction, after relation/scope/flagged/aggregation filtering)
    # meets the threshold is disclosed but not expanded — paths cannot route
    # through it. Exact source/target endpoints are exempt.
    out_neighbors: dict[str, list[str]] = {}
    for nid in projection.nodes:
        nb = _eligible_out_neighbors(projection, nid, relset, **ov)
        if nb:
            out_neighbors[nid] = nb
    no_expand_hubs = frozenset(
        nid for nid, nb in out_neighbors.items()
        if nid != src and nid != tgt and len(nb) >= hub_threshold
    )

    paths, truncated, entered_hubs = _enumerate_paths(
        projection, src, tgt, relset, max_depth=max_depth, seed_ids=seed_ids,
        include_flagged=include_flagged, include_aggregation=include_aggregation,
        cross_engagement=cross_engagement, no_expand_hubs=no_expand_hubs,
    )

    total = len(paths)
    representative = None
    alternate = 0
    if paths:
        min_len = min(len(p) for p in paths)
        shortest = sorted((p for p in paths if len(p) == min_len), key=_path_hop_key)
        representative = _path_view(shortest[0])
        alternate = min(total - 1, ALT_PATH_CAP)

    reached_nodes = {nid for p in paths for nid, _rel in p}
    hub_disclosures = []
    hidden_all: set[str] = set()
    for h in sorted(entered_hubs):
        hidden = sorted(n for n in out_neighbors.get(h, []) if n not in reached_nodes)
        hidden_all.update(hidden)
        hub_disclosures.append({"id": h, "fanout": len(out_neighbors.get(h, [])),
                                "hidden_candidate_ids": hidden, "hidden_count": len(hidden)})
    exclusions = _empty_exclusions()
    exclusions["hub_suppressed"] = len(hidden_all)

    result = {
        "source": src,
        "target": tgt,
        "path_found": bool(paths),
        "representative_path": representative,
        "total_path_count": min(total, ALT_PATH_CAP),
        "alternate_path_count": alternate,
        "hubs": hub_disclosures,
        "relations": relset,
    }
    truncation = {"alternate_paths_truncated": True, "cap": ALT_PATH_CAP} if truncated else None
    envelope = _envelope(
        command, True, _scope_str(projection),
        trust_override=include_flagged, aggregation_override=include_aggregation,
        exclusions=exclusions,
        bounds=_bounds(limit=None, max_depth=max_depth, hub_threshold=hub_threshold),
        diagnostics=_diagnostics_block(cycles=_cycle_views(projection), truncation=truncation),
        result=result, error=None,
    )
    return QueryResult(envelope=envelope, human_text=_render_path(result, envelope),
                       exit_code=0, is_error=False)


# --------------------------------------------------------------------------- #
# affected
# --------------------------------------------------------------------------- #

def _eligible_dependents(projection, node_id, relset, *, seed_ids, include_flagged,
                         include_aggregation, cross_engagement):
    """Return ``(kept, excluded)`` dependent sources of ``node_id``.

    ``kept`` is the list of distinct dependent sources ``s`` (``s --dep-->
    node_id``) that survive transit filtering. ``excluded`` is a list of
    ``(source_id, primary_reason)`` for those filtered out, one entry per
    distinct source under its single highest-precedence reason.
    """
    kept: list[str] = []
    excluded: list[tuple[str, str]] = []
    seen: set[str] = set()
    for e in projection.in_edges(node_id):
        if e.relation not in relset or not e.is_dependency_relation:
            continue
        if e.source_id in seen:
            continue
        reasons = _transit_reasons(e, e.source_id, projection, seed_ids=seed_ids,
                                   include_flagged=include_flagged,
                                   include_aggregation=include_aggregation,
                                   cross_engagement=cross_engagement)
        seen.add(e.source_id)
        if reasons:
            excluded.append((e.source_id, _primary_exclusion_reason(reasons)))
        else:
            kept.append(e.source_id)
    return kept, excluded


def affected(config: FolioConfig, seed: str, *, scope_arg=None, relations=None, max_depth=None,
             limit=None, hub_threshold=None, include_flagged=False, include_aggregation=False,
             cross_engagement=False) -> QueryResult:
    command = "graph affected"
    max_depth = DEPTH_DEFAULT if max_depth is None else min(max_depth, DEPTH_MAX)
    limit = LIMIT_DEFAULT if limit is None else min(limit, LIMIT_MAX)
    hub_threshold = HUB_DEFAULT if hub_threshold is None else min(max(hub_threshold, HUB_MIN), HUB_MAX)
    projection, err = _prepare(config, command, scope_arg)
    if err is not None:
        return err
    relset = _selected_relations(relations)

    status, value = _resolve_seed(projection, seed)
    if status == "seed_not_found":
        return _error_result(command, "seed_not_found",
                             f"No document matches '{seed}' in scope {_scope_str(projection)}.",
                             [], scope=_scope_str(projection))
    if status == "ambiguous_title":
        return _error_result(command, "ambiguous_title",
                             f"Title '{seed}' matches multiple documents; specify an exact id.",
                             value, scope=_scope_str(projection))
    seed_id = value
    if not _admissible(projection, seed_id, cross_engagement=cross_engagement):
        return _error_result(command, "endpoint_out_of_scope",
                             f"Seed '{seed_id}' is not in the active scope {_scope_str(projection)}.",
                             [], scope=_scope_str(projection),
                             bounds=_bounds(limit=limit, max_depth=max_depth, hub_threshold=hub_threshold),
                             diagnostics=_diagnostics_block(cycles=_cycle_views(projection)))

    seed_ids = {seed_id}
    overrides = dict(seed_ids=seed_ids, include_flagged=include_flagged,
                     include_aggregation=include_aggregation, cross_engagement=cross_engagement)

    result_depth: dict[str, int] = {}
    hubs: dict[str, int] = {}
    blocked_preds: dict[str, set] = {}
    excluded_primary: dict[str, str] = {}  # node id -> single highest-precedence reason
    visited = {seed_id}
    q = deque([(seed_id, 0)])
    while q:
        node, depth = q.popleft()
        deps, excluded = _eligible_dependents(projection, node, relset, **overrides)
        for ex_id, reason in excluded:
            prev = excluded_primary.get(ex_id)
            if prev is None or _EXCLUSION_PRECEDENCE.index(reason) < _EXCLUSION_PRECEDENCE.index(prev):
                excluded_primary[ex_id] = reason
        if node != seed_id and len(deps) >= hub_threshold:
            hubs[node] = len(deps)
            blocked_preds[node] = set(deps)
            continue
        if depth >= max_depth:
            continue
        for s in deps:
            if s not in visited:
                visited.add(s)
                result_depth[s] = depth + 1
                q.append((s, depth + 1))

    final_set = set(result_depth)
    hidden_all = set()
    per_hub_hidden: dict[str, list] = {}
    for h, preds in blocked_preds.items():
        hh = sorted(p for p in preds if p not in final_set)
        per_hub_hidden[h] = hh
        hidden_all.update(hh)

    ordered = sorted(final_set, key=lambda nid: (result_depth[nid], nid))
    total = len(ordered)
    emitted = ordered[:limit]
    truncation = None
    if total > limit:
        truncation = {"emitted": len(emitted), "total": total, "limit_applied": limit}

    # Representative/alternate paths must respect the SAME hub-suppressed reachable
    # graph the reverse traversal used: a forward path back to the seed may not
    # route through a hub whose dependents the affected search refused to expand.
    suppressed = frozenset(hubs)
    results = []
    for nid in emitted:
        node = projection.nodes[nid]
        paths, _trunc, _eh = _enumerate_paths(
            projection, nid, seed_id, relset, max_depth=max_depth, seed_ids={nid, seed_id},
            include_flagged=include_flagged, include_aggregation=include_aggregation,
            cross_engagement=cross_engagement, no_enter_hubs=suppressed,
        )
        rep = None
        alt = 0
        if paths:
            min_len = min(len(p) for p in paths)
            shortest = sorted((p for p in paths if len(p) == min_len), key=_path_hop_key)
            rep = _path_view(shortest[0])
            # Only additional paths of the representative's minimum length.
            alt = min(len(shortest) - 1, ALT_PATH_CAP)
        results.append({
            "node": _node_view(node),
            "min_depth": result_depth[nid],
            "representative_path_to_seed": rep,
            "alternate_path_count": alt,
            "is_hub": nid in hubs,
            "hub_fanout": hubs.get(nid),
        })

    hub_disclosures = [
        {"id": h, "fanout": hubs[h], "hidden_candidate_ids": per_hub_hidden.get(h, []),
         "hidden_count": len(per_hub_hidden.get(h, []))}
        for h in sorted(hubs)
    ]

    exclusions = _empty_exclusions()
    exclusions["hub_suppressed"] = len(hidden_all)
    # Each unique excluded dependent counted exactly once, under one reason.
    for reason in excluded_primary.values():
        counter = _REASON_TO_COUNTER.get(reason)
        if counter:
            exclusions[counter] += 1

    result = {
        "seed": seed_id,
        "affected": results,
        "affected_count": total,
        "emitted_count": len(emitted),
        "hubs": hub_disclosures,
        "hidden_behind_hubs": sorted(hidden_all),
        "hidden_count": len(hidden_all),
        "relations": relset,
    }
    envelope = _envelope(
        command, True, _scope_str(projection),
        trust_override=include_flagged, aggregation_override=include_aggregation,
        exclusions=exclusions,
        bounds=_bounds(limit=limit, max_depth=max_depth, hub_threshold=hub_threshold),
        diagnostics=_diagnostics_block(cycles=_cycle_views(projection), truncation=truncation),
        result=result, error=None,
    )
    return QueryResult(envelope=envelope, human_text=_render_affected(result, envelope),
                       exit_code=0, is_error=False)


# --------------------------------------------------------------------------- #
# Human rendering (record-boundary truncation at 12,000 chars)
# --------------------------------------------------------------------------- #

def _footer(emitted, total, bounds, more_hint) -> str:
    applied = []
    if bounds.get("max_depth") is not None:
        applied.append(f"depth={bounds['max_depth']}")
    if bounds.get("limit") is not None:
        applied.append(f"limit={bounds['limit']}")
    if bounds.get("hub_threshold") is not None:
        applied.append(f"hub-threshold={bounds['hub_threshold']}")
    return (f"\n— Showing {emitted} of {total} records. "
            f"Bounds: {', '.join(applied) or 'none'}. {more_hint}")


_FOOTER_RESERVE = 600


def _fit_records(header: str, records: list[str]) -> list[str]:
    """Return the prefix of records that fits within the char budget."""
    budget = HUMAN_MAX_CHARS - len(header) - _FOOTER_RESERVE
    out, running = [], 0
    for rec in records:
        if running + len(rec) > budget:
            break
        out.append(rec)
        running += len(rec)
    return out


def _cycle_line(envelope) -> str:
    cycles = envelope["diagnostics"]["cycles"]
    if not cycles:
        return ""
    reps = ", ".join(c["representative"] for c in cycles)
    return f"\n⚠ in-scope supersedes cycle(s) present (disclosed, not traversed): {reps}\n"


def _render_explain(result, envelope) -> str:
    node = result["node"]
    header = (f"# explain {node.get('id')} — {node.get('title')}\n"
              f"scope: {envelope['scope']} | type: {node.get('type')} | "
              f"review: {node.get('review_status')}\n\n")
    records = [f"→ [{v['relation']}] {v['other_id']} ({v['origin_class']}, "
               f"trust={v['trust_posture']}, eligible={v['traversal_eligible']})\n"
               for v in result["outgoing"]]
    records += [f"← [{v['relation']}] {v['other_id']} ({v['origin_class']}, "
                f"trust={v['trust_posture']}, eligible={v['traversal_eligible']})\n"
                for v in result["incoming"]]
    fit = _fit_records(header, records)
    footer = _footer(len(fit), result["total_edges"], envelope["bounds"],
                     f"Re-run with --limit {result['total_edges']} or --json for the full result.")
    return header + "".join(fit) + _cycle_line(envelope) + footer


def _render_path(result, envelope) -> str:
    header = f"# path {result['source']} → {result['target']}  (scope {envelope['scope']})\n\n"
    if not result["path_found"]:
        return header + "No directed dependency path.\n" + _cycle_line(envelope)
    rep = result["representative_path"]
    chain = " → ".join(rep["node_ids"])
    capped = " (capped)" if result["total_path_count"] >= ALT_PATH_CAP else ""
    body = (f"shortest ({rep['length']} hops): {chain}\n"
            f"total paths: {result['total_path_count']}{capped} | "
            f"alternates: {result['alternate_path_count']}\n")
    return header + body + _cycle_line(envelope)


def _render_affected(result, envelope) -> str:
    header = (f"# affected {result['seed']}  (scope {envelope['scope']})\n"
              f"{result['affected_count']} affected; {result['hidden_count']} hidden behind "
              f"{len(result['hubs'])} hub(s)\n\n")
    records = []
    for r in result["affected"]:
        hub = " [HUB]" if r["is_hub"] else ""
        records.append(f"- {r['node']['id']} (depth {r['min_depth']}){hub}\n")
    fit = _fit_records(header, records)
    footer = _footer(len(fit), result["affected_count"], envelope["bounds"],
                     f"Re-run with --limit {result['affected_count']} or --json for the full result.")
    return header + "".join(fit) + _cycle_line(envelope) + footer


def render_json(result: QueryResult) -> str:
    return json.dumps(result.envelope, indent=2, ensure_ascii=True)
