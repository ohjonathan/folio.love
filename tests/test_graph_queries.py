"""Tier-4 gold-scenario and boundary tests for `folio graph explain/path/affected`.

Each GT-* test reproduces the exact intent of the frozen scenario in
`tests/validation/tier4_graph_traversal_demand_oracles.py`. Additional tests
cover the required determinism, privacy, override, bounds, and no-write
contracts. All tests are credential-free and drive the real CLI.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml
from click.testing import CliRunner

from folio.cli import cli
from tests.graph_fixtures import ACTIVE_SCOPE, build_gold_corpus, nid

REF = "ref_dd-interview-guide-template"
runner = CliRunner()


def _run(cfg, *args):
    return runner.invoke(cli, ["--config", str(cfg), "graph", *args])


def _result(res):
    assert res.exit_code == 0, res.output
    return json.loads(res.output)["result"]


def _envelope(res):
    return json.loads(res.output)


def _short(node_id: str) -> str:
    return node_id.split("_")[-1]


# --------------------------------------------------------------------------- #
# Explain (GT-EXP-01 .. GT-EXP-04)
# --------------------------------------------------------------------------- #

def test_gt_exp_01_explain_hub_full_context(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "explain", nid("investment-thesis"), "--scope", ACTIVE_SCOPE, "--json")
    r = _result(res)
    out = {(v["relation"], _short(v["other_id"])) for v in r["outgoing"]}
    inc = {(v["relation"], _short(v["other_id"])) for v in r["incoming"]}
    assert out == {("depends_on", "engagement"), ("draws_from", "market-sizing"),
                   ("relates_to", "market-hypothesis")}
    assert inc == {
        ("draws_from", "valuation"), ("draws_from", "final-deck"), ("draws_from", "risk-memo"),
        ("draws_from", "synergy-memo"), ("draws_from", "ops-memo"), ("draws_from", "steerco-update"),
        ("draws_from", "daily"), ("impacts", "01"), ("impacts", "02"),
    }
    # digest incoming edge is shown (badged), not hidden.
    daily = next(v for v in r["incoming"] if _short(v["other_id"]) == "daily")
    assert daily["origin_class"] == "digest_aggregation"
    assert "digest" in daily["badges"]


def test_gt_exp_02_explain_flagged_seed(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    r = _result(_run(cfg, "explain", nid("customer-refs"), "--scope", ACTIVE_SCOPE, "--json"))
    assert r["node"]["review_status"] == "flagged"
    assert r["node"]["review_flags"] == ["unvalidated_claim_slide_3"]
    assert r["outgoing"] == []
    assert {(v["relation"], _short(v["other_id"])) for v in r["incoming"]} == {("draws_from", "valuation")}


def test_gt_exp_03_ambiguous_title_refusal(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "explain", "Market sizing model", "--scope", ACTIVE_SCOPE, "--json")
    assert res.exit_code == 1
    env = _envelope(res)
    assert env["ok"] is False
    assert env["result"] is None
    assert env["error"]["code"] == "ambiguous_title"
    assert set(env["error"]["candidates"]) == {nid("market-sizing"), nid("market-sizing-draft")}


def test_gt_exp_04_supersession_backlink(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    r = _result(_run(cfg, "explain", nid("draft-deck"), "--scope", ACTIVE_SCOPE, "--json"))
    assert r["outgoing"] == []
    assert {(v["relation"], _short(v["other_id"])) for v in r["incoming"]} == {("supersedes", "final-deck")}


# --------------------------------------------------------------------------- #
# Path (GT-PATH-01 .. GT-PATH-03)
# --------------------------------------------------------------------------- #

def test_gt_path_01_directed_shortest_and_alternates(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    r = _result(_run(cfg, "path", nid("final-deck"), nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--json"))
    assert r["path_found"] is True
    assert r["total_path_count"] == 3
    assert r["alternate_path_count"] == 2
    assert [_short(x) for x in r["representative_path"]["node_ids"]] == \
        ["final-deck", "investment-thesis", "market-sizing"]


def test_gt_path_02_reverse_no_path_is_success(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "path", nid("market-sizing"), nid("final-deck"), "--scope", ACTIVE_SCOPE, "--json")
    assert res.exit_code == 0
    r = _result(res)
    assert r["path_found"] is False
    assert r["total_path_count"] == 0
    assert r["alternate_path_count"] == 0
    assert r["representative_path"] is None


def test_gt_path_03_out_of_scope_endpoint_refusal(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "path", nid("final-deck"), nid("tam"), "--scope", ACTIVE_SCOPE, "--json")
    assert res.exit_code == 1
    env = _envelope(res)
    assert env["error"]["code"] == "endpoint_out_of_scope"
    assert env["exclusions"]["out_of_scope_endpoints"] == 1


# --------------------------------------------------------------------------- #
# Affected (GT-AFF-01 .. GT-AFF-04)
# --------------------------------------------------------------------------- #

def _affected_ids(r):
    return sorted(_short(a["node"]["id"]) for a in r["affected"])


def test_gt_aff_01_weakener(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    r = _result(_run(cfg, "affected", nid("valuation"), "--scope", ACTIVE_SCOPE, "--json"))
    assert _affected_ids(r) == ["final-deck"]


def test_gt_aff_02_hub_suppression(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE,
               "--hub-threshold", "5", "--json")
    r = _result(res)
    assert _affected_ids(r) == ["final-deck", "investment-thesis", "valuation"]
    assert len(r["hubs"]) == 1
    hub = r["hubs"][0]
    assert _short(hub["id"]) == "investment-thesis"
    assert hub["fanout"] == 6
    assert sorted(_short(x) for x in hub["hidden_candidate_ids"]) == \
        ["ops-memo", "risk-memo", "steerco-update", "synergy-memo"]
    assert sorted(_short(x) for x in r["hidden_behind_hubs"]) == \
        ["ops-memo", "risk-memo", "steerco-update", "synergy-memo"]


def test_gt_aff_03_flagged_seed_allowed(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    r = _result(_run(cfg, "affected", nid("customer-refs"), "--scope", ACTIVE_SCOPE, "--json"))
    assert _affected_ids(r) == ["final-deck", "valuation"]


def test_gt_aff_04_unscoped_seed_refusal(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "affected", REF, "--scope", ACTIVE_SCOPE, "--json")
    assert res.exit_code == 1
    assert _envelope(res)["error"]["code"] == "endpoint_out_of_scope"


# --------------------------------------------------------------------------- #
# Cross-cutting (GT-XCUT-01 .. GT-XCUT-03)
# --------------------------------------------------------------------------- #

def test_gt_xcut_01_active_scope_ambiguity(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "affected", nid("market-sizing"), "--json")  # no --scope
    assert res.exit_code == 1
    env = _envelope(res)
    assert env["error"]["code"] == "scope_ambiguous"
    assert env["error"]["candidates"] == ["clienta_ddq126", "clienta_growth225", "clientb_mktent124"]


def test_gt_xcut_02_cross_client_relates_to_disclosed_but_redacted(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    r = _result(_run(cfg, "explain", nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--json"))
    out = {(v["relation"], _short(v["other_id"])): v for v in r["outgoing"]}
    assert set(out) == {("supersedes", "market-sizing-draft"), ("relates_to", "tam-model")}
    # Cross-client target is disclosed by ID only — no title/metadata leak.
    xclient = out[("relates_to", "tam-model")]
    assert xclient["other_title"] is None
    assert not xclient["traversal_eligible"]
    # In-engagement supersedes target keeps its title.
    assert out[("supersedes", "market-sizing-draft")]["other_title"] == "Market sizing model"
    assert {(v["relation"], _short(v["other_id"])) for v in r["incoming"]} == {
        ("draws_from", "investment-thesis"), ("draws_from", "valuation"), ("draws_from", "daily"),
    }


def test_gt_xcut_03_supersedes_cycle_doctor_finding(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = runner.invoke(cli, ["--config", str(cfg), "graph", "doctor", "--json"])
    assert res.exit_code == 0
    findings = json.loads(res.output)["findings"]
    cycles = [f for f in findings if f["code"] == "supersedes_cycle"]
    assert len(cycles) == 1
    assert cycles[0]["severity"] == "high"
    assert {nid("pricing-a"), nid("pricing-b")} == set(cycles[0]["detail"].replace(" -> ", " ").split()) & {
        nid("pricing-a"), nid("pricing-b")}
    assert cycles[0]["subject_id"] == nid("pricing-b")  # lexicographically smallest full id


# --------------------------------------------------------------------------- #
# Required additional contracts
# --------------------------------------------------------------------------- #

def test_deterministic_repeated_json_is_byte_identical(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    a = _run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--hub-threshold", "5", "--json").output
    b = _run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--hub-threshold", "5", "--json").output
    assert a == b
    e = _run(cfg, "explain", nid("investment-thesis"), "--scope", ACTIVE_SCOPE, "--json").output
    f = _run(cfg, "explain", nid("investment-thesis"), "--scope", ACTIVE_SCOPE, "--json").output
    assert e == f


def _library_hash(library: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(library.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(library).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def test_library_state_and_files_unchanged_after_queries(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    library = tmp_path / "library"
    before_files = sorted(p.relative_to(library).as_posix() for p in library.rglob("*") if p.is_file())
    before_hash = _library_hash(library)
    _run(cfg, "explain", nid("investment-thesis"), "--scope", ACTIVE_SCOPE, "--json")
    _run(cfg, "path", nid("final-deck"), nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--json")
    _run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--hub-threshold", "5", "--json")
    after_files = sorted(p.relative_to(library).as_posix() for p in library.rglob("*") if p.is_file())
    assert before_files == after_files  # no generated artifacts
    assert _library_hash(library) == before_hash  # byte-identical library state


def test_envelope_key_order_is_stable(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    env = _envelope(_run(cfg, "explain", nid("valuation"), "--scope", ACTIVE_SCOPE, "--json"))
    assert list(env.keys()) == [
        "schema_version", "command", "ok", "scope", "trust_override_active",
        "aggregation_override_active", "exclusions", "bounds", "diagnostics", "result", "error",
    ]
    assert env["schema_version"] == "1.1"


def test_seed_not_found_structured_error(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "explain", "no-such-document-anywhere", "--scope", ACTIVE_SCOPE, "--json")
    assert res.exit_code == 1
    env = _envelope(res)
    assert env["error"]["code"] == "seed_not_found"
    assert env["ok"] is False and env["result"] is None


def test_scope_not_found_structured_error(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "explain", nid("valuation"), "--scope", "ClientA/no_such_engagement", "--json")
    assert res.exit_code == 1
    assert _envelope(res)["error"]["code"] == "scope_not_found"


def test_click_validation_error_exit_2(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    # --relation only accepts depends_on/draws_from; supersedes is rejected by Click.
    res = _run(cfg, "path", nid("final-deck"), nid("market-sizing"),
               "--scope", ACTIVE_SCOPE, "--relation", "supersedes")
    assert res.exit_code == 2
    # Out-of-range bound also rejected (no clamp).
    res2 = _run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE, "--max-depth", "99")
    assert res2.exit_code == 2


def test_cross_client_refusal_even_with_cross_engagement(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    res = _run(cfg, "path", nid("market-sizing"), nid("tam-model"),
               "--scope", ACTIVE_SCOPE, "--cross-engagement", "--json")
    assert res.exit_code == 1
    assert _envelope(res)["error"]["code"] == "endpoint_out_of_scope"


def test_cross_engagement_opt_in_admits_same_client_endpoint(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    # market-hypothesis is ClientA/growth225 (cross-engagement, same client). Without
    # --cross-engagement it is out of scope; with it, the endpoint is admitted (no
    # dependency path exists via relates_to, so path_found is False but exit 0).
    without = _run(cfg, "path", nid("investment-thesis"), nid("market-hypothesis"),
                   "--scope", ACTIVE_SCOPE, "--json")
    assert _envelope(without)["error"]["code"] == "endpoint_out_of_scope"
    with_flag = _run(cfg, "path", nid("investment-thesis"), nid("market-hypothesis"),
                     "--scope", ACTIVE_SCOPE, "--cross-engagement", "--json")
    assert with_flag.exit_code == 0
    assert _result(with_flag)["path_found"] is False


def test_aggregation_override_includes_digest_transit(tmp_path):
    cfg = build_gold_corpus(tmp_path)
    # Without override the flagged digest is excluded from affected(market-sizing).
    default = _result(_run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE,
                           "--hub-threshold", "5", "--json"))
    assert "daily" not in _affected_ids(default)
    # digest node is also flagged, so it needs BOTH overrides to appear as transit.
    both = _result(_run(cfg, "affected", nid("market-sizing"), "--scope", ACTIVE_SCOPE,
                        "--hub-threshold", "5", "--include-aggregation", "--include-flagged", "--json"))
    assert "daily" in _affected_ids(both)


def test_empty_topology_is_valid(tmp_path):
    # Single node, no edges.
    library = tmp_path / "library"
    library.mkdir()
    decks = {
        "clientx_eng1_evidence_20260101_solo": {
            "id": "clientx_eng1_evidence_20260101_solo", "title": "Solo", "type": "evidence",
            "markdown_path": "eng1/solo.md", "deck_dir": "eng1",
            "client": "ClientX", "engagement": "clientx_eng1", "review_status": "clean",
            "source_relative_path": "solo.pptx", "source_hash": "solo-hash", "version": 1,
        }
    }
    (library / "registry.json").write_text(json.dumps({"_schema_version": 2, "decks": decks}))
    note = library / "eng1" / "solo.md"
    note.parent.mkdir(parents=True)
    note.write_text("---\nid: clientx_eng1_evidence_20260101_solo\ntitle: Solo\ntype: evidence\n"
                    "client: ClientX\nengagement: clientx_eng1\nreview_status: clean\n---\n\n# Solo\n")
    cfg = tmp_path / "folio.yaml"
    cfg.write_text(yaml.dump({"library_root": str(library)}))

    # Only one distinct engagement -> scope auto-resolves.
    r = _result(_run(cfg, "explain", "clientx_eng1_evidence_20260101_solo", "--json"))
    assert r["outgoing"] == [] and r["incoming"] == []
    aff = _run(cfg, "affected", "clientx_eng1_evidence_20260101_solo", "--json")
    assert aff.exit_code == 0
    assert _result(aff)["affected"] == []


# --------------------------------------------------------------------------- #
# operator_authored origin extension (schema 1.1)
# --------------------------------------------------------------------------- #

def _authored_mini_lib(tmp_path):
    """A mini library with an analysis source and an evidence target, no edge yet."""
    lib = tmp_path / "library"
    lib.mkdir(parents=True)
    cfg = tmp_path / "folio.yaml"
    cfg.write_text(yaml.dump({"library_root": str(lib)}))

    def note(rel, fm):
        p = lib / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")

    note("C/e/analysis/synthesis/src.md",
         {"id": "src", "title": "Src", "type": "analysis", "subtype": "synthesis",
          "client": "C", "engagement": "e", "review_status": "active", "modified": "2026-07-01"})
    note("C/e/evidence/tgt.md",
         {"id": "tgt", "title": "Tgt", "type": "evidence", "client": "C", "engagement": "e",
          "review_status": "active", "modified": "2026-07-01"})
    decks = {
        "src": {"id": "src", "title": "Src", "markdown_path": "C/e/analysis/synthesis/src.md",
                "deck_dir": "C/e/analysis/synthesis", "type": "analysis", "subtype": "synthesis",
                "client": "C", "engagement": "e", "review_status": "active", "modified": "2026-07-01"},
        "tgt": {"id": "tgt", "title": "Tgt", "markdown_path": "C/e/evidence/tgt.md",
                "deck_dir": "C/e/evidence", "type": "evidence", "client": "C", "engagement": "e",
                "review_status": "active", "modified": "2026-07-01"},
    }
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": decks}))
    return cfg, lib


def _cli(cfg, *args):
    return CliRunner().invoke(cli, ["--config", str(cfg), *args])


def _lib_hash(lib: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(lib.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(lib).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def test_explain_exposes_operator_authored_edge(tmp_path):
    cfg, lib = _authored_mini_lib(tmp_path)
    assert _cli(cfg, "links", "add", "src", "tgt", "--relation", "draws_from",
                "--reason", "uses evidence").exit_code == 0
    env = _envelope(_cli(cfg, "graph", "explain", "src", "--scope", "C/e", "--json"))
    assert env["schema_version"] == "1.1"
    out = env["result"]["outgoing"]
    edge = next(e for e in out if e["relation"] == "draws_from" and e["other_id"] == "tgt")
    assert edge["origin_class"] == "operator_authored"
    assert set(edge["authorship"]) == {"relationship_id", "relation", "target_id", "authoring_source"}
    assert "authored" in edge["badges"]
    assert edge["traversal_eligible"] is True


def test_operator_authored_edge_traversed_and_removal_changes_results(tmp_path):
    cfg, lib = _authored_mini_lib(tmp_path)
    _cli(cfg, "links", "add", "src", "tgt", "--relation", "draws_from", "--reason", "r")

    path_env = _envelope(_cli(cfg, "graph", "path", "src", "tgt", "--scope", "C/e", "--json"))
    assert path_env["result"]["path_found"] is True
    aff = _envelope(_cli(cfg, "graph", "affected", "tgt", "--scope", "C/e", "--json"))
    assert any(a["node"]["id"] == "src" for a in aff["result"]["affected"])

    # Remove the edge -> graph results change.
    assert _cli(cfg, "links", "remove", "src", "tgt", "--relation", "draws_from",
                "--reason", "rm").exit_code == 0
    path_after = _envelope(_cli(cfg, "graph", "path", "src", "tgt", "--scope", "C/e", "--json"))
    assert path_after["result"]["path_found"] is False
    aff_after = _envelope(_cli(cfg, "graph", "affected", "tgt", "--scope", "C/e", "--json"))
    assert not any(a["node"]["id"] == "src" for a in aff_after["result"]["affected"])


def test_graph_commands_readonly_with_operator_authored_edge(tmp_path):
    cfg, lib = _authored_mini_lib(tmp_path)
    _cli(cfg, "links", "add", "src", "tgt", "--relation", "draws_from", "--reason", "r")
    before = _lib_hash(lib)
    _cli(cfg, "graph", "explain", "src", "--scope", "C/e", "--json")
    _cli(cfg, "graph", "path", "src", "tgt", "--scope", "C/e", "--json")
    _cli(cfg, "graph", "affected", "tgt", "--scope", "C/e", "--json")
    assert _lib_hash(lib) == before


def test_frozen_gold_corpus_has_no_authorship_receipts(tmp_path):
    """Guards the 'classification unchanged' claim: the frozen corpus carries no
    operator-authorship receipts, so every GT scenario is byte-identical."""
    cfg = build_gold_corpus(tmp_path)
    lib = Path(yaml.safe_load(cfg.read_text())["library_root"])
    for md in lib.rglob("*.md"):
        assert "authored_relationships" not in md.read_text(encoding="utf-8")
