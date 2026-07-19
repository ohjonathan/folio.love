"""Unit and mini-corpus tests for graph projection, scope, and query internals."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import yaml
from click.testing import CliRunner

from folio.cli import cli
from folio.graph_projection import build_projection, detect_supersedes_cycles
from folio.graph_scope import ResolvedScope, ScopeRefusal, resolve_scope
from folio.tracking import registry as registry_mod

runner = CliRunner()


def _write_lib(tmp_path: Path, docs: list[dict], *, defaults=None):
    """Write a mini Folio library from a list of doc specs.

    Each doc dict: id, title, type, client, engagement, plus optional
    review_status, review_flags, subtype, source_hash, relations (dict),
    llm_metadata (dict).
    Returns (config_namespace, registry_data, config_path).
    """
    library = tmp_path / "library"
    library.mkdir(parents=True, exist_ok=True)
    decks = {}
    for d in docs:
        eng = d.get("engagement")
        sub = (d.get("client") or "shared") + "/" + (eng or "reference")
        md = f"{sub}/{d['id']}.md"
        entry = {"id": d["id"], "title": d["title"], "type": d["type"],
                 "markdown_path": md, "deck_dir": sub}
        for k in ("client", "engagement", "review_status", "review_flags", "subtype", "source_hash"):
            if d.get(k) is not None:
                entry[k] = d[k]
        decks[d["id"]] = entry

        fm = {"id": d["id"], "title": d["title"], "type": d["type"], "status": "active"}
        for k in ("client", "engagement", "review_status", "review_flags", "subtype", "source_hash"):
            if d.get(k) is not None:
                fm[k] = d[k]
        fm.update(d.get("relations", {}))
        if d.get("llm_metadata") is not None:
            fm["_llm_metadata"] = d["llm_metadata"]
        note = library / md
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text("---\n" + yaml.dump(fm, sort_keys=False, allow_unicode=True) + "---\n\n# "
                        + d["title"] + "\n", encoding="utf-8")

    registry = {"_schema_version": 2, "decks": decks}
    (library / "registry.json").write_text(json.dumps(registry))
    config_path = tmp_path / "folio.yaml"
    config_path.write_text(yaml.dump({"library_root": str(library)}))
    defaults_ns = SimpleNamespace(client=None, engagement=None)
    if defaults:
        defaults_ns = SimpleNamespace(**defaults)
    config = SimpleNamespace(library_root=library, defaults=defaults_ns)
    return config, registry, config_path


# --------------------------------------------------------------------------- #
# Scope resolution tiers
# --------------------------------------------------------------------------- #

def test_scope_explicit_resolves(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "evidence", "client": "C1", "engagement": "e1"},
    ])
    r = resolve_scope(reg, config, scope_arg="C1/e1")
    assert isinstance(r, ResolvedScope) and (r.client, r.engagement) == ("C1", "e1")


def test_scope_malformed_arg_is_scope_required(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "evidence", "client": "C1", "engagement": "e1"},
    ])
    r = resolve_scope(reg, config, scope_arg="no-slash")
    assert isinstance(r, ScopeRefusal) and r.code == "scope_required"


def test_scope_defaults_resolve(tmp_path):
    config, reg, _ = _write_lib(
        tmp_path,
        [{"id": "a", "title": "A", "type": "evidence", "client": "C1", "engagement": "e1"},
         {"id": "b", "title": "B", "type": "evidence", "client": "C1", "engagement": "e2"}],
        defaults={"client": "C1", "engagement": "e2"},
    )
    r = resolve_scope(reg, config, scope_arg=None)
    assert isinstance(r, ResolvedScope) and (r.client, r.engagement) == ("C1", "e2")


def test_scope_single_pair_auto_resolves(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "evidence", "client": "C1", "engagement": "e1"},
        {"id": "b", "title": "B", "type": "evidence", "client": "C1", "engagement": "e1"},
    ])
    r = resolve_scope(reg, config, scope_arg=None)
    assert isinstance(r, ResolvedScope) and (r.client, r.engagement) == ("C1", "e1")


def test_scope_ambiguous_and_not_found(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "evidence", "client": "C1", "engagement": "e1"},
        {"id": "b", "title": "B", "type": "evidence", "client": "C2", "engagement": "e2"},
    ])
    amb = resolve_scope(reg, config, scope_arg=None)
    assert isinstance(amb, ScopeRefusal) and amb.code == "scope_ambiguous"
    assert amb.candidates == ("e1", "e2")
    nf = resolve_scope(reg, config, scope_arg="C1/nope")
    assert isinstance(nf, ScopeRefusal) and nf.code == "scope_not_found"


# --------------------------------------------------------------------------- #
# Supersedes cycle detector
# --------------------------------------------------------------------------- #

def test_detect_supersedes_cycles_normalizes_to_smallest_id():
    cyc = detect_supersedes_cycles([("b", "a"), ("a", "b")], {"a", "b"})
    assert len(cyc) == 1
    assert cyc[0].representative == "a"
    assert cyc[0].normalized == ("a", "b")
    assert cyc[0].members == ("a", "b")


def test_detect_supersedes_cycles_three_cycle_and_acyclic():
    three = detect_supersedes_cycles([("c", "a"), ("a", "b"), ("b", "c")], {"a", "b", "c"})
    assert len(three) == 1 and three[0].representative == "a"
    assert detect_supersedes_cycles([("a", "b"), ("b", "c")], {"a", "b", "c"}) == []
    # Out-of-scope members are not detected as an in-scope cycle.
    assert detect_supersedes_cycles([("a", "b"), ("b", "a")], {"a"}) == []


# --------------------------------------------------------------------------- #
# Origin classes (all three)
# --------------------------------------------------------------------------- #

def test_three_origin_classes(tmp_path):
    receipt = {"links": {"confirmed_relationships": [
        {"proposal_id": "p1", "relation": "draws_from", "target_id": "src", "producer": "gpt",
         "basis_fingerprint": "bf1", "confirmed_at": "2026-01-01T00:00:00Z",
         "confirmation_source": "folio links confirm"}]}}
    config, reg, cfg = _write_lib(tmp_path, [
        {"id": "src", "title": "Source", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "promoted", "title": "Promoted", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}, "llm_metadata": receipt},
        {"id": "dig", "title": "Digest", "type": "analysis", "subtype": "digest", "client": "C",
         "engagement": "e", "relations": {"draws_from": ["src"]}},
        {"id": "legacy", "title": "Legacy", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    origins = {}
    for e in proj.edges:
        origins[e.source_id] = e.origin_class
    assert origins["promoted"] == "proposal_promoted"
    assert origins["dig"] == "digest_aggregation"
    assert origins["legacy"] == "legacy_or_unattributed"
    # Confirmation identity carries no volatile timestamp/source fields.
    promoted_edge = next(e for e in proj.edges if e.source_id == "promoted")
    assert set(promoted_edge.confirmation) == {"proposal_id", "relation", "target_id",
                                               "producer", "basis_fingerprint"}


def _authored_meta(target="src", relation="draws_from", source_id="x"):
    from folio import link_authoring as la
    rid = la.mint_relationship_id(source_id, relation, target, la.AUTHORING_SOURCE_LINKS_ADD)
    return {"links": {"authored_relationships": [
        {"relationship_id": rid, "relation": relation, "target_id": target,
         "authoring_source": "folio links add", "rationale": "why", "authored_at": "2026-01-01T00:00:00Z"}]}}


def test_four_way_origin_precedence(tmp_path):
    confirm = {"links": {"confirmed_relationships": [
        {"proposal_id": "p1", "relation": "draws_from", "target_id": "src", "producer": "gpt",
         "basis_fingerprint": "bf", "confirmed_at": "2026-01-01T00:00:00Z",
         "confirmation_source": "folio links confirm"}]}}
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "src", "title": "Source", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "authored", "title": "Authored", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}, "llm_metadata": _authored_meta(source_id="authored")},
        {"id": "authored_digest", "title": "AuthoredDigest", "type": "analysis", "subtype": "digest",
         "client": "C", "engagement": "e", "relations": {"draws_from": ["src"]},
         "llm_metadata": _authored_meta(source_id="authored_digest")},
        {"id": "dig_auto", "title": "DigestAuto", "type": "analysis", "subtype": "digest",
         "client": "C", "engagement": "e", "relations": {"draws_from": ["src"]}},
        {"id": "promoted", "title": "Promoted", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}, "llm_metadata": confirm},
        {"id": "legacy", "title": "Legacy", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    origins = {e.source_id: e.origin_class for e in proj.edges}
    assert origins["authored"] == "operator_authored"
    assert origins["authored_digest"] == "operator_authored"  # authorship outranks digest
    assert origins["dig_auto"] == "digest_aggregation"          # digest auto-edge (no receipt)
    assert origins["promoted"] == "proposal_promoted"
    assert origins["legacy"] == "legacy_or_unattributed"


def test_operator_authored_identity_strips_volatile(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "src", "title": "Source", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "authored", "title": "Authored", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}, "llm_metadata": _authored_meta(source_id="authored")},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    edge = next(e for e in proj.edges if e.source_id == "authored")
    assert edge.origin_class == "operator_authored"
    assert set(edge.authorship) == {"relationship_id", "relation", "target_id", "authoring_source"}
    assert "authored_at" not in edge.authorship and "rationale" not in edge.authorship


def test_operator_authored_outranks_confirmation_but_exposes_both(tmp_path):
    from folio import link_authoring as la
    rid = la.mint_relationship_id("both", "draws_from", "src", la.AUTHORING_SOURCE_LINKS_ADD)
    meta = {"links": {
        "authored_relationships": [
            {"relationship_id": rid, "relation": "draws_from", "target_id": "src",
             "authoring_source": "folio links add", "rationale": "r", "authored_at": "2026-01-01T00:00:00Z"}],
        "confirmed_relationships": [
            {"proposal_id": "p", "relation": "draws_from", "target_id": "src", "producer": "gpt",
             "basis_fingerprint": "bf", "confirmed_at": "2026-01-01T00:00:00Z",
             "confirmation_source": "folio links confirm"}],
    }}
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "src", "title": "Source", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "both", "title": "Both", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["src"]}, "llm_metadata": meta},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    edge = next(e for e in proj.edges if e.source_id == "both")
    assert edge.origin_class == "operator_authored"
    assert edge.authorship is not None and edge.confirmation is not None


# --------------------------------------------------------------------------- #
# Parallel + reciprocal edges preserved
# --------------------------------------------------------------------------- #

def test_parallel_and_reciprocal_edges_preserved(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"depends_on": ["b"], "draws_from": ["b"], "relates_to": ["c"]}},
        {"id": "b", "title": "B", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "c", "title": "C", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"relates_to": ["a"]}},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    ab = [(e.source_id, e.relation, e.target_id) for e in proj.edges
          if e.source_id == "a" and e.target_id == "b"]
    assert ("a", "depends_on", "b") in ab and ("a", "draws_from", "b") in ab  # parallel typed
    recip = {(e.source_id, e.relation, e.target_id) for e in proj.edges if e.relation == "relates_to"}
    assert ("a", "relates_to", "c") in recip and ("c", "relates_to", "a") in recip  # reciprocal


# --------------------------------------------------------------------------- #
# Malformed / orphaned / duplicate
# --------------------------------------------------------------------------- #

def test_malformed_orphaned_duplicate_relationships(tmp_path):
    config, reg, _ = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"depends_on": ["b", "b", 123], "draws_from": "ghost",
                       "supersedes": ["x", "y"]}},
        {"id": "b", "title": "B", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "x", "title": "X", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "y", "title": "Y", "type": "evidence", "client": "C", "engagement": "e"},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    codes = {d["code"] for d in proj.diagnostics}
    # Duplicate 'b' collapsed to one edge; non-string 123 -> malformed diagnostic.
    ab = [e for e in proj.edges if e.source_id == "a" and e.target_id == "b" and e.relation == "depends_on"]
    assert len(ab) == 1
    assert "malformed_relation_item" in codes
    # Orphan target 'ghost' (draws_from) kept but not present.
    ghost = next(e for e in proj.edges if e.target_id == "ghost")
    assert ghost.target_present is False
    assert "orphaned_canonical_relation" in codes
    # Singular 'supersedes' with 2 targets -> excluded with diagnostic.
    assert "singular_relation_multivalued" in codes
    assert not any(e.relation == "supersedes" for e in proj.edges if e.source_id == "a")


# --------------------------------------------------------------------------- #
# Unicode-equivalent title resolution
# --------------------------------------------------------------------------- #

def test_unicode_equivalent_title_resolution(tmp_path):
    composed = "Café strategy"  # NFC (é as single codepoint)
    decomposed = "Café strategy"  # NFD (e + combining acute)
    config, reg, cfg = _write_lib(tmp_path, [
        {"id": "u1", "title": composed, "type": "evidence", "client": "C", "engagement": "e"},
    ])
    res = runner.invoke(cli, ["--config", str(cfg), "graph", "explain", decomposed,
                              "--scope", "C/e", "--json"])
    assert res.exit_code == 0, res.output
    assert json.loads(res.output)["result"]["node"]["id"] == "u1"


# --------------------------------------------------------------------------- #
# In- vs out-of-scope ambiguity
# --------------------------------------------------------------------------- #

def test_in_vs_out_of_scope_title_ambiguity(tmp_path):
    cfg = _write_lib(tmp_path, [
        {"id": "in1", "title": "Shared Title", "type": "evidence", "client": "C", "engagement": "e1"},
        {"id": "out1", "title": "Shared Title", "type": "evidence", "client": "C", "engagement": "e2"},
    ])[2]
    # Only one in-scope match -> resolves (out-of-scope same-title is not a candidate).
    res = runner.invoke(cli, ["--config", str(cfg), "graph", "explain", "Shared Title",
                              "--scope", "C/e1", "--json"])
    assert res.exit_code == 0, res.output
    assert json.loads(res.output)["result"]["node"]["id"] == "in1"


def test_both_in_scope_title_is_ambiguous(tmp_path):
    cfg = _write_lib(tmp_path, [
        {"id": "in1", "title": "Dup Title", "type": "evidence", "client": "C", "engagement": "e1"},
        {"id": "in2", "title": "Dup Title", "type": "evidence", "client": "C", "engagement": "e1"},
    ])[2]
    res = runner.invoke(cli, ["--config", str(cfg), "graph", "explain", "Dup Title",
                              "--scope", "C/e1", "--json"])
    assert res.exit_code == 1
    assert json.loads(res.output)["error"]["code"] == "ambiguous_title"


# --------------------------------------------------------------------------- #
# Fingerprint determinism
# --------------------------------------------------------------------------- #

def test_fingerprint_deterministic_across_builds(tmp_path):
    docs = [
        {"id": "sless", "title": "Sourceless", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["backed"]}},
        {"id": "backed", "title": "Backed", "type": "evidence", "client": "C", "engagement": "e",
         "source_hash": "abc123"},
    ]
    config, reg, _ = _write_lib(tmp_path, docs)
    p1 = build_projection(config, reg, ResolvedScope("C", "e"))
    p2 = build_projection(config, reg, ResolvedScope("C", "e"))
    assert p1.nodes["sless"].source_fingerprint == p2.nodes["sless"].source_fingerprint
    assert p1.nodes["sless"].source_fingerprint.startswith("sha256:")
    # Source-backed node uses registry source_hash.
    assert p1.nodes["backed"].source_fingerprint == "sha256:abc123"


# --------------------------------------------------------------------------- #
# No proposal-state reads
# --------------------------------------------------------------------------- #

# --------------------------------------------------------------------------- #
# D.4 regression fixes
# --------------------------------------------------------------------------- #

def test_digest_endpoint_is_exempt_from_transit_filter(tmp_path):
    # X draws_from D where D is an in-scope digest node. D as an endpoint must
    # not be filtered as digest transit (D.2 peer blocker).
    cfg = _write_lib(tmp_path, [
        {"id": "x", "title": "X", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["d"]}},
        {"id": "d", "title": "D", "type": "analysis", "subtype": "digest", "client": "C",
         "engagement": "e", "review_status": "clean"},
    ])[2]
    # path X -> D finds the 1-hop path (endpoint digest exempt).
    r = json.loads(runner.invoke(cli, ["--config", str(cfg), "graph", "path", "x", "d",
                                        "--scope", "C/e", "--json"]).output)["result"]
    assert r["path_found"] is True and r["representative_path"]["node_ids"] == ["x", "d"]
    # affected D (digest seed) yields X with a non-null representative path.
    a = json.loads(runner.invoke(cli, ["--config", str(cfg), "graph", "affected", "d",
                                        "--scope", "C/e", "--json"]).output)["result"]
    assert [x["node"]["id"] for x in a["affected"]] == ["x"]
    assert a["affected"][0]["representative_path_to_seed"] is not None


def test_stale_registry_cross_client_is_redacted_by_frontmatter(tmp_path):
    # Registry says ClientA/e1 but the document's frontmatter authoritatively
    # says ClientB — it must be redacted, not disclosed (D.2 alignment blocker).
    library = tmp_path / "library"
    library.mkdir()
    decks = {"leak": {"id": "leak", "title": "SECRET ClientB Title", "type": "evidence",
                      "markdown_path": "a/leak.md", "deck_dir": "a",
                      "client": "ClientA", "engagement": "e1"}}
    (library / "registry.json").write_text(json.dumps({"_schema_version": 2, "decks": decks}))
    note = library / "a" / "leak.md"
    note.parent.mkdir(parents=True)
    note.write_text("---\nid: leak\ntitle: SECRET ClientB Title\ntype: evidence\n"
                    "client: ClientB\nengagement: e2\ntags: [confidential-clientb]\n---\n\n# x\n")
    cfg = tmp_path / "folio.yaml"
    cfg.write_text(yaml.dump({"library_root": str(library)}))
    # Title resolution must NOT find the cross-client doc in the in-scope index.
    res = runner.invoke(cli, ["--config", str(cfg), "graph", "explain", "SECRET ClientB Title",
                              "--scope", "ClientA/e1", "--json"])
    assert res.exit_code == 1
    assert json.loads(res.output)["error"]["code"] == "seed_not_found"
    # And the projection stub carries no title/tags/path.
    config = SimpleNamespace(library_root=library, defaults=SimpleNamespace(client=None, engagement=None))
    proj = build_projection(config, json.loads((library / "registry.json").read_text()),
                            ResolvedScope("ClientA", "e1"))
    assert proj.nodes["leak"].scope_class == "cross_client"
    assert proj.nodes["leak"].title is None and proj.nodes["leak"].tags == ()


def test_corrupt_registry_row_is_structured_error_not_crash(tmp_path):
    # A deck row that is a dict but missing required fields must yield a
    # structured canonical_graph_invalid error, not a TypeError crash (D.2
    # adversarial blocker).
    library = tmp_path / "library"
    library.mkdir()
    decks = {"a": {"id": "a", "title": "A"}}  # missing markdown_path/deck_dir
    (library / "registry.json").write_text(json.dumps({"_schema_version": 2, "decks": decks}))
    cfg = tmp_path / "folio.yaml"
    cfg.write_text(yaml.dump({"library_root": str(library)}))
    res = runner.invoke(cli, ["--config", str(cfg), "graph", "explain", "a", "--scope", "C/e", "--json"])
    assert res.exit_code == 1
    assert json.loads(res.output)["error"]["code"] == "canonical_graph_invalid"


def test_affected_aggregation_excluded_not_double_counted(tmp_path):
    # A single digest node reached as a dependent via a depends_on edge (primary
    # reason digest_node) AND a draws_from edge (primary reason digest_aggregation)
    # must be counted once in aggregation_excluded (D.2 adversarial blocker + §13.7).
    cfg = _write_lib(tmp_path, [
        {"id": "seed", "title": "Seed", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "a", "title": "A", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "b", "title": "B", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "dig", "title": "Dig", "type": "analysis", "subtype": "digest", "client": "C",
         "engagement": "e", "relations": {"depends_on": ["a"], "draws_from": ["b"]}},
    ])[2]
    r = json.loads(runner.invoke(cli, ["--config", str(cfg), "graph", "affected", "seed",
                                        "--scope", "C/e", "--json"]).output)
    assert r["exclusions"]["aggregation_excluded"] == 1


def test_pending_proposals_are_not_read_as_edges(tmp_path):
    pending = {"gpt": {"axes": {"relationships": {"proposals": [
        {"relation": "draws_from", "target_id": "b", "lifecycle_state": "pending",
         "basis_fingerprint": "bf"}]}}}}
    config, reg, cfg = _write_lib(tmp_path, [
        {"id": "a", "title": "A", "type": "analysis", "client": "C", "engagement": "e",
         "llm_metadata": pending},
        {"id": "b", "title": "B", "type": "evidence", "client": "C", "engagement": "e"},
    ])
    proj = build_projection(config, reg, ResolvedScope("C", "e"))
    # The pending proposal must NOT become a canonical edge.
    assert not any(e.source_id == "a" for e in proj.edges)


# --------------------------------------------------------------------------- #
# Corrective pass — Fix 1: path hub-threshold enforcement
# --------------------------------------------------------------------------- #

def _hub_path_lib(tmp_path):
    # Only route S -> T is S -> H -> T; H has out-degree 3 ({T, d1, d2}).
    return _write_lib(tmp_path, [
        {"id": "s", "title": "S", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["h"]}},
        {"id": "h", "title": "H", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["t", "d1", "d2"]}},
        {"id": "t", "title": "T", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "d1", "title": "D1", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "d2", "title": "D2", "type": "evidence", "client": "C", "engagement": "e"},
    ])[2]


def _path(cfg, src, tgt, *extra):
    return runner.invoke(cli, ["--config", str(cfg), "graph", "path", src, tgt,
                               "--scope", "C/e", "--json", *extra])


def test_path_low_hub_threshold_blocks_expansion_through_intermediate_hub(tmp_path):
    cfg = _hub_path_lib(tmp_path)
    res = _path(cfg, "s", "t", "--hub-threshold", "3")
    assert res.exit_code == 0
    d = json.loads(res.output)["result"]
    assert d["path_found"] is False  # H (degree 3 >= 3) is a hub, not expanded
    assert [hub["id"] for hub in d["hubs"]] == ["h"]
    assert d["hubs"][0]["fanout"] == 3
    assert d["hubs"][0]["hidden_candidate_ids"] == ["d1", "d2", "t"]
    assert json.loads(res.output)["exclusions"]["hub_suppressed"] == 3


def test_path_higher_hub_threshold_allows_the_path(tmp_path):
    cfg = _hub_path_lib(tmp_path)
    d = json.loads(_path(cfg, "s", "t", "--hub-threshold", "4").output)["result"]
    assert d["path_found"] is True
    assert d["representative_path"]["node_ids"] == ["s", "h", "t"]
    assert d["hubs"] == []


def test_path_exact_source_endpoint_is_not_suppressed(tmp_path):
    cfg = _hub_path_lib(tmp_path)
    # H is the source here; even at threshold 3 (H out-degree 3) it must expand.
    d = json.loads(_path(cfg, "h", "t", "--hub-threshold", "3").output)["result"]
    assert d["path_found"] is True
    assert d["representative_path"]["node_ids"] == ["h", "t"]


def test_path_hub_disclosure_is_deterministic(tmp_path):
    cfg = _hub_path_lib(tmp_path)
    a = _path(cfg, "s", "t", "--hub-threshold", "3").output
    b = _path(cfg, "s", "t", "--hub-threshold", "3").output
    assert a == b  # byte-identical


def test_affected_representative_does_not_route_through_suppressed_hub(tmp_path):
    # X is reached via non-hub A; B is a hub. X must NOT select/count the route
    # X -> B -> SEED that the reverse traversal refused to expand.
    cfg = _write_lib(tmp_path, [
        {"id": "seed", "title": "Seed", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "anode", "title": "A", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "bhub", "title": "Bhub", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "xnode", "title": "X", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["anode", "bhub"]}},
        {"id": "p1", "title": "P1", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["bhub"]}},
        {"id": "p2", "title": "P2", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["bhub"]}},
        {"id": "p3", "title": "P3", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["bhub"]}},
    ])[2]
    r = json.loads(runner.invoke(cli, ["--config", str(cfg), "graph", "affected", "seed",
                                        "--scope", "C/e", "--hub-threshold", "3", "--json"]).output)["result"]
    ids = {a["node"]["id"] for a in r["affected"]}
    assert ids == {"anode", "bhub", "xnode"}
    assert [h["id"] for h in r["hubs"]] == ["bhub"]
    assert set(r["hidden_behind_hubs"]) == {"p1", "p2", "p3"}
    x = next(a for a in r["affected"] if a["node"]["id"] == "xnode")
    assert x["representative_path_to_seed"]["node_ids"] == ["xnode", "anode", "seed"]
    assert "bhub" not in x["representative_path_to_seed"]["node_ids"]
    assert x["alternate_path_count"] == 0  # the hub route is not counted


# --------------------------------------------------------------------------- #
# Corrective pass — Fix 2: missing/malformed registry -> registry_corrupt
# --------------------------------------------------------------------------- #

import pytest  # noqa: E402


def _library_without_registry(tmp_path):
    library = tmp_path / "library"
    library.mkdir()
    cfg = tmp_path / "folio.yaml"
    cfg.write_text(yaml.dump({"library_root": str(library)}))
    return library, cfg


@pytest.mark.parametrize("command,args", [
    ("explain", ["x"]),
    ("path", ["x", "y"]),
    ("affected", ["x"]),
])
@pytest.mark.parametrize("mode", ["missing", "malformed"])
def test_missing_or_malformed_registry_is_registry_corrupt(tmp_path, command, args, mode):
    library, cfg = _library_without_registry(tmp_path)
    if mode == "malformed":
        (library / "registry.json").write_text("{ this is not valid json ")
    res = runner.invoke(cli, ["--config", str(cfg), "graph", command, *args,
                              "--scope", "C/e", "--json"])
    assert res.exit_code == 1
    env = json.loads(res.output)  # parses cleanly => no duplicate prose mixed in
    assert env["ok"] is False
    assert env["result"] is None
    assert env["error"]["code"] == "registry_corrupt"


# --------------------------------------------------------------------------- #
# Corrective pass — Fix 3: affected alternate count = same-min-length only
# --------------------------------------------------------------------------- #

def test_affected_alternate_count_excludes_longer_paths(tmp_path):
    # N -> SEED (len 1, direct) and N -> M -> SEED (len 2). No second shortest.
    cfg = _write_lib(tmp_path, [
        {"id": "seed", "title": "Seed", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "m", "title": "M", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "n", "title": "N", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed", "m"]}},
    ])[2]
    r = json.loads(runner.invoke(cli, ["--config", str(cfg), "graph", "affected", "seed",
                                        "--scope", "C/e", "--json"]).output)["result"]
    n = next(a for a in r["affected"] if a["node"]["id"] == "n")
    assert n["representative_path_to_seed"]["length"] == 1
    assert n["alternate_path_count"] == 0  # the longer path is not counted


def test_affected_alternate_count_counts_equal_length_shortest(tmp_path):
    # N -> P -> SEED and N -> Q -> SEED, both length 2; no direct path.
    cfg = _write_lib(tmp_path, [
        {"id": "seed", "title": "Seed", "type": "evidence", "client": "C", "engagement": "e"},
        {"id": "p", "title": "P", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "q", "title": "Q", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["seed"]}},
        {"id": "n", "title": "N", "type": "analysis", "client": "C", "engagement": "e",
         "relations": {"draws_from": ["p", "q"]}},
    ])[2]
    r = json.loads(runner.invoke(cli, ["--config", str(cfg), "graph", "affected", "seed",
                                        "--scope", "C/e", "--json"]).output)["result"]
    n = next(a for a in r["affected"] if a["node"]["id"] == "n")
    assert n["representative_path_to_seed"]["length"] == 2
    assert n["alternate_path_count"] == 1
