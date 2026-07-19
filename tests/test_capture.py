"""Unit + CLI tests for `folio links add` / `folio links remove` (capture core).

Covers the spec §6–§10 contract matrix: validation trees, scope gate, flagged
gate, idempotency, receipts, fingerprint, atomic rollback, lock contention,
determinism, and the JSON/exit contract.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from folio import capture
from folio.config import FolioConfig
from folio.cli import cli
from folio.envelope import CaptureError
from folio.output.diagram_notes import _parse_frontmatter_from_content


# --------------------------------------------------------------------------- #
# Fixture library
# --------------------------------------------------------------------------- #

def _note(library_root: Path, rel: str, fm: dict, body: str = "\n\nBody paragraph.\n") -> None:
    p = library_root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("---\n" + yaml.dump(fm, sort_keys=False, allow_unicode=True) + "---" + body,
                 encoding="utf-8")


def _reg_entry(did, rel, typ, client, engagement, *, subtype=None, review_status="active"):
    e = {"id": did, "title": f"title-{did}", "markdown_path": rel,
         "deck_dir": str(Path(rel).parent), "type": typ, "client": client,
         "engagement": engagement, "review_status": review_status, "modified": "2026-07-01"}
    if subtype:
        e["subtype"] = subtype
    return e


def build_library(tmp_path: Path) -> tuple[FolioConfig, Path, Path]:
    lib = tmp_path / "library"
    lib.mkdir(parents=True)
    cfg_path = tmp_path / "folio.yaml"
    cfg_path.write_text(yaml.dump({"library_root": str(lib)}))

    docs = {
        "a_src": ("ClientA/e1/analysis/synthesis/a_src.md",
                  {"id": "a_src", "title": "Source Analysis", "type": "analysis",
                   "subtype": "synthesis", "client": "ClientA", "engagement": "e1",
                   "review_status": "active", "modified": "2026-07-01"}),
        "d_src": ("ClientA/e1/deliverable/deck/d_src.md",
                  {"id": "d_src", "title": "Deck", "type": "deliverable", "subtype": "deck",
                   "client": "ClientA", "engagement": "e1", "review_status": "active",
                   "modified": "2026-07-01"}),
        "ev_same": ("ClientA/e1/evidence/ev_same.md",
                    {"id": "ev_same", "title": "Ev Same", "type": "evidence",
                     "client": "ClientA", "engagement": "e1", "review_status": "active",
                     "modified": "2026-07-01"}),
        "ctx_noeng": ("ClientA/context/ctx.md",
                      {"id": "ctx_noeng", "title": "Ctx", "type": "context",
                       "client": "ClientA", "review_status": "active", "modified": "2026-07-01"}),
        "ref_global": ("_reference/ref.md",
                       {"id": "ref_global", "title": "Ref", "type": "reference",
                        "review_status": "active", "modified": "2026-07-01"}),
        "x_client": ("SecretClient/e9/evidence/x.md",
                     {"id": "x_client", "title": "Secret Title", "type": "evidence",
                      "client": "SecretClient", "engagement": "e9", "review_status": "active",
                      "modified": "2026-07-01"}),
        "cross_eng": ("ClientA/e2/evidence/ce.md",
                      {"id": "cross_eng", "title": "CrossEng", "type": "evidence",
                       "client": "ClientA", "engagement": "e2", "review_status": "active",
                       "modified": "2026-07-01"}),
        "flagged_ev": ("ClientA/e1/evidence/fl.md",
                       {"id": "flagged_ev", "title": "Flagged", "type": "evidence",
                        "client": "ClientA", "engagement": "e1", "review_status": "flagged",
                        "modified": "2026-07-01"}),
        "unscoped": ("ClientA/misc/us.md",
                     {"id": "unscoped", "title": "Unscoped", "type": "evidence",
                      "client": "ClientA", "review_status": "active", "modified": "2026-07-01"}),
    }
    decks = {}
    for did, (rel, fm) in docs.items():
        _note(lib, rel, fm)
        decks[did] = _reg_entry(did, rel, fm["type"], fm.get("client"), fm.get("engagement"),
                                subtype=fm.get("subtype"), review_status=fm.get("review_status", "active"))
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": decks}))
    return FolioConfig.load(cfg_path), cfg_path, lib


def _fm(lib: Path, rel: str) -> dict:
    return _parse_frontmatter_from_content((lib / rel).read_text(encoding="utf-8"))


def _run(cfg_path: Path, *args):
    return CliRunner().invoke(cli, ["--config", str(cfg_path), *args])


A_SRC = "ClientA/e1/analysis/synthesis/a_src.md"


# --------------------------------------------------------------------------- #
# add — happy paths
# --------------------------------------------------------------------------- #

def test_add_depends_on_context_target(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    res = capture.add_relationship(cfg, "a_src", "ctx_noeng", relation="depends_on", reason="r")
    assert res.changed and res.result["origin"] == "operator_authored"
    assert res.result["scope"] == "same_client_context"
    fm = _fm(lib, A_SRC)
    assert fm["depends_on"] == ["ctx_noeng"]
    rec = fm["_llm_metadata"]["links"]["authored_relationships"]
    assert len(rec) == 1 and rec[0]["relation"] == "depends_on"
    assert rec[0]["authoring_source"] == "folio links add"


def test_add_draws_from_same_engagement(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    res = capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert res.changed and res.result["scope"] == "in_engagement"
    assert _fm(lib, A_SRC)["draws_from"] == ["ev_same"]


def test_add_global_reference(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    res = capture.add_relationship(cfg, "a_src", "ref_global", relation="draws_from", reason="r")
    assert res.changed and res.result["scope"] == "global_reference"


def test_add_from_deliverable_source(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    res = capture.add_relationship(cfg, "d_src", "ev_same", relation="draws_from", reason="r")
    assert res.changed


# --------------------------------------------------------------------------- #
# add — refusals
# --------------------------------------------------------------------------- #

def test_add_self_link(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "a_src", relation="depends_on", reason="r")
    assert ei.value.code == "self_link"


def test_add_invalid_source_type(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "ev_same", "ctx_noeng", relation="draws_from", reason="r")
    assert ei.value.code == "source_type_invalid"


def test_add_source_not_found(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "nope", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "source_not_found"


def test_add_target_not_found(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "nope", relation="draws_from", reason="r")
    assert ei.value.code == "target_not_found"


def test_add_cross_client_refused_without_leaking_metadata(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "x_client", relation="draws_from", reason="r")
    err = ei.value
    assert err.code == "cross_client_forbidden"
    # The target's client and title must not leak into the message.
    assert "SecretClient" not in err.message
    assert "Secret Title" not in err.message
    assert "x_client" in err.message  # operator-supplied id is fine


def test_add_cross_engagement_requires_opt_in(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "cross_eng", relation="draws_from", reason="r")
    assert ei.value.code == "cross_engagement_requires_opt_in"
    assert "--cross-engagement" in ei.value.message


def test_add_cross_engagement_opt_in(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    res = capture.add_relationship(cfg, "a_src", "cross_eng", relation="draws_from",
                                   reason="r", cross_engagement=True)
    assert res.changed and res.result["scope"] == "cross_engagement"


def test_add_flagged_requires_opt_in(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "flagged_ev", relation="draws_from", reason="r")
    assert ei.value.code == "flagged_input_requires_opt_in"
    assert "--include-flagged" in ei.value.message


def test_add_flagged_opt_in(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    res = capture.add_relationship(cfg, "a_src", "flagged_ev", relation="draws_from",
                                   reason="r", include_flagged=True)
    assert res.changed


def test_add_unscoped_target(tmp_path):
    cfg, _, _ = build_library(tmp_path)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "unscoped", relation="draws_from", reason="r")
    assert ei.value.code == "target_unscoped"


# --------------------------------------------------------------------------- #
# idempotency + no provenance fabrication
# --------------------------------------------------------------------------- #

def test_add_idempotent_noop(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="first")
    before = (lib / A_SRC).read_bytes()
    res = capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="second")
    assert not res.changed and res.result["changed"] is False
    assert (lib / A_SRC).read_bytes() == before  # nothing rewritten


def test_idempotent_add_of_legacy_edge_does_not_fabricate_receipt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    # Seed a legacy draws_from edge (no receipt) directly in frontmatter.
    fm = _fm(lib, A_SRC)
    fm["draws_from"] = ["ev_same"]
    (lib / A_SRC).write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")
    res = capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="x")
    assert not res.changed
    fm2 = _fm(lib, A_SRC)
    links_meta = fm2.get("_llm_metadata", {}).get("links", {})
    assert "authored_relationships" not in links_meta  # legacy edge not relabeled


# --------------------------------------------------------------------------- #
# canonical sort/dedup, body preservation, modified sync, fingerprint
# --------------------------------------------------------------------------- #

def test_canonical_sort_and_dedup(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    capture.add_relationship(cfg, "a_src", "ref_global", relation="draws_from", reason="r")
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    df = _fm(lib, A_SRC)["draws_from"]
    assert df == sorted(df, key=str.lower)
    assert len(df) == len(set(df))


def test_body_preserved_byte_for_byte(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    tricky_body = "\n\n# Heading\n\n```yaml\nfoo: bar\n---\nnot: frontmatter\n```\n\nÜnïcödé and — dashes.\n"
    _note(lib, A_SRC, {"id": "a_src", "title": "Source Analysis", "type": "analysis",
                       "subtype": "synthesis", "client": "ClientA", "engagement": "e1",
                       "review_status": "active", "modified": "2026-07-01"}, body=tricky_body)
    content = (lib / A_SRC).read_text(encoding="utf-8")
    body_after_fm = content.split("---", 2)[2]
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    new_content = (lib / A_SRC).read_text(encoding="utf-8")
    assert new_content.split("---", 2)[2] == body_after_fm


def test_registry_modified_synced(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    reg = json.loads((lib / "registry.json").read_text())
    fm = _fm(lib, A_SRC)
    assert reg["decks"]["a_src"]["modified"] == fm["modified"]


def test_fingerprint_recompute_and_removal(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert "input_fingerprint" in _fm(lib, A_SRC)["_llm_metadata"]["graph"]
    capture.remove_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    graph_meta = _fm(lib, A_SRC).get("_llm_metadata", {}).get("graph", {})
    assert "input_fingerprint" not in graph_meta  # pruned when no inputs remain


# --------------------------------------------------------------------------- #
# remove — receipts, repair, cleanup, previous_origin
# --------------------------------------------------------------------------- #

def test_remove_appends_receipt_and_previous_origin(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="add")
    res = capture.remove_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="rm")
    assert res.changed and res.result["previous_origin"] == "operator_authored"
    fm = _fm(lib, A_SRC)
    removed = fm["_llm_metadata"]["links"]["removed_relationships"]
    assert removed[-1]["previous_origin"] == "operator_authored"
    assert removed[-1]["removal_source"] == "folio links remove"
    assert "ev_same" not in fm.get("draws_from", [])
    # authorship receipt was cleaned up
    authored = fm["_llm_metadata"]["links"].get("authored_relationships", [])
    assert not any(r["target_id"] == "ev_same" and r["relation"] == "draws_from" for r in authored)


def test_remove_idempotent_noop_appends_nothing(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    before = (lib / A_SRC).read_bytes()
    res = capture.remove_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="rm")
    assert not res.changed
    assert (lib / A_SRC).read_bytes() == before


def test_remove_cleanup_scoped_by_relation_and_target(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    # Same target via BOTH relations.
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="a")
    capture.add_relationship(cfg, "a_src", "ev_same", relation="depends_on", reason="b")
    capture.remove_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="rm")
    fm = _fm(lib, A_SRC)
    authored = fm["_llm_metadata"]["links"]["authored_relationships"]
    # depends_on receipt to the same target must survive.
    assert any(r["relation"] == "depends_on" and r["target_id"] == "ev_same" for r in authored)
    assert not any(r["relation"] == "draws_from" and r["target_id"] == "ev_same" for r in authored)


def test_remove_repairs_dangling_edge(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    # Seed a dangling draws_from directly.
    fm = _fm(lib, A_SRC)
    fm["draws_from"] = ["ghost_target", "ev_same"]
    (lib / A_SRC).write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")
    res = capture.remove_relationship(cfg, "a_src", "ghost_target", relation="draws_from", reason="repair")
    assert res.changed and res.result["previous_origin"] == "legacy_or_unattributed"
    assert _fm(lib, A_SRC)["draws_from"] == ["ev_same"]


def test_previous_origin_matches_read_path_classification(tmp_path):
    """Write-path previous_origin agrees with the graph read-path _classify_origin."""
    from folio import graph_projection as gp
    cfg, _, lib = build_library(tmp_path)
    capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    fm = _fm(lib, A_SRC)
    authorship = gp._authorship_index(fm)
    receipts = gp._confirmation_index(fm)
    origin, _, _ = gp._classify_origin(False, "draws_from", authorship, receipts, "ev_same")
    res = capture.remove_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert res.result["previous_origin"] == origin == "operator_authored"


# --------------------------------------------------------------------------- #
# registry_corrupt, frontmatter_corrupt, path_escape
# --------------------------------------------------------------------------- #

def test_registry_corrupt_refused(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    (lib / "registry.json").write_text("{ not valid json ]")
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "registry_corrupt"


def test_frontmatter_corrupt_id_mismatch(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    _note(lib, A_SRC, {"id": "WRONG", "title": "x", "type": "analysis", "client": "ClientA",
                       "engagement": "e1", "review_status": "active", "modified": "2026-07-01"})
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "frontmatter_corrupt"


def test_path_escape_symlink(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    outside = tmp_path / "outside.md"
    outside.write_text("---\nid: a_src\ntype: analysis\n---\n")
    # Point the registry markdown_path at a symlink escaping the root.
    link = lib / "escape.md"
    link.symlink_to(outside)
    reg = json.loads((lib / "registry.json").read_text())
    reg["decks"]["a_src"]["markdown_path"] = "escape.md"
    (lib / "registry.json").write_text(json.dumps(reg))
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "path_escape"


# --------------------------------------------------------------------------- #
# lock contention + atomic rollback
# --------------------------------------------------------------------------- #

def test_lock_contention(tmp_path):
    from folio.lock import library_lock
    cfg, _, lib = build_library(tmp_path)
    with library_lock(lib.resolve(), "held"):
        with pytest.raises(CaptureError) as ei:
            capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "lock_unavailable"


def test_atomic_write_text_cleans_tmp_on_failure(tmp_path, monkeypatch):
    target = tmp_path / "x.md"

    def boom(self, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(Path, "replace", boom)
    with pytest.raises(OSError):
        capture._atomic_write_text(target, "content")
    assert not (tmp_path / "x.md.tmp").exists()  # orphan cleaned up
    assert not target.exists()


def test_double_fault_manual_recovery(tmp_path, monkeypatch):
    cfg, _, lib = build_library(tmp_path)
    from folio.tracking import registry as registry_mod

    monkeypatch.setattr(registry_mod, "save_registry", lambda *a, **k: (_ for _ in ()).throw(OSError("x")))
    monkeypatch.setattr(capture, "_atomic_write_bytes",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("restore failed")))
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "write_failed"
    assert ei.value.extra.get("recovery") == "manual_required"


def test_add_malformed_remaining_row_does_not_crash_json(tmp_path):
    # A present-but-malformed registry row already listed in the source's
    # canonical set must not crash the recompute during a valid new add.
    cfg, cfg_path, lib = build_library(tmp_path)
    fm = _fm(lib, A_SRC)
    fm["draws_from"] = ["badrow"]
    (lib / A_SRC).write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")
    reg = json.loads((lib / "registry.json").read_text())
    reg["decks"]["badrow"] = {"id": "badrow"}  # malformed row, no markdown_path
    (lib / "registry.json").write_text(json.dumps(reg))
    r = _run(cfg_path, "links", "add", "a_src", "ctx_noeng", "--relation", "depends_on",
             "--reason", "r", "--json")
    assert r.exit_code == 0
    env = json.loads(r.output)
    assert env["ok"] is True  # valid envelope, no traceback


def test_atomic_rollback_on_registry_failure(tmp_path, monkeypatch):
    cfg, _, lib = build_library(tmp_path)
    before = (lib / A_SRC).read_bytes()
    reg_before = (lib / "registry.json").read_bytes()

    from folio.tracking import registry as registry_mod

    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(registry_mod, "save_registry", boom)
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "write_failed"
    assert ei.value.extra.get("recovery") == "rolled_back"
    # Library is byte-identical after the handled failure.
    assert (lib / A_SRC).read_bytes() == before
    assert (lib / "registry.json").read_bytes() == reg_before


# --------------------------------------------------------------------------- #
# CLI: exit codes + JSON contract
# --------------------------------------------------------------------------- #

def test_cli_add_json_success(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from",
             "--reason", "r", "--json")
    assert r.exit_code == 0
    env = json.loads(r.output)
    assert env["schema_version"] == "1.0" and env["command"] == "links.add"
    assert env["ok"] is True and env["result"]["origin"] == "operator_authored"


def test_cli_empty_reason_is_exit_2(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from", "--reason", "   ")
    assert r.exit_code == 2


def test_cli_bad_relation_is_exit_2(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "supersedes", "--reason", "r")
    assert r.exit_code == 2


def test_cli_domain_error_json_stdout_only(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "x_client", "--relation", "draws_from",
             "--reason", "r", "--json")
    assert r.exit_code == 1
    env = json.loads(r.output)
    assert env["ok"] is False and env["error"]["code"] == "cross_client_forbidden"
    assert r.stderr.strip() == ""  # no duplicate prose on stderr


def test_cli_domain_error_human_stderr(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "x_client", "--relation", "draws_from", "--reason", "r")
    assert r.exit_code == 1
    assert "cross_client_forbidden" in r.stderr
    # Combined output equals stderr → nothing was written to stdout in human mode.
    assert r.output.strip() == r.stderr.strip()


def test_cli_noop_exit_zero(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from", "--reason", "r")
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from", "--reason", "again")
    assert r.exit_code == 0 and "No change" in r.output


def test_cli_no_absolute_paths_in_output(tmp_path):
    cfg, cfg_path, lib = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from",
             "--reason", "r", "--json")
    assert str(lib) not in r.output
    env = json.loads(r.output)
    assert not env["result"]["output_path"].startswith("/")


def test_cli_json_result_keys_stable(tmp_path):
    cfg, cfg_path, _ = build_library(tmp_path)
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from",
             "--reason", "r", "--json")
    env = json.loads(r.output)
    assert set(env.keys()) == {"schema_version", "command", "ok", "result", "error"}


# --------------------------------------------------------------------------- #
# Corrective pass (PR #97): missing registry + fail-closed target containment
# --------------------------------------------------------------------------- #

def test_add_missing_registry_is_registry_corrupt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    (lib / "registry.json").unlink()
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "registry_corrupt"


def test_remove_missing_registry_is_registry_corrupt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    (lib / "registry.json").unlink()
    with pytest.raises(CaptureError) as ei:
        capture.remove_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "registry_corrupt"


def test_cli_add_missing_registry_json_one_envelope(tmp_path):
    cfg, cfg_path, lib = build_library(tmp_path)
    (lib / "registry.json").unlink()
    r = _run(cfg_path, "links", "add", "a_src", "ev_same", "--relation", "draws_from",
             "--reason", "r", "--json")
    assert r.exit_code == 1
    env = json.loads(r.output)               # exactly one JSON envelope, parseable
    assert env["ok"] is False and env["error"]["code"] == "registry_corrupt"
    assert "Traceback" not in r.output and "Traceback" not in r.stderr
    assert r.stderr.strip() == ""            # no duplicate prose on stderr


def _register_symlinked_target(lib, tmp_path):
    """Register 'sneaky' as same-client while its markdown_path is a symlink to
    an outside cross-client document. Returns nothing; mutates the registry."""
    outside = tmp_path / "outside" / "secret.md"
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_text("---\nid: secret\ntitle: Secret Title\ntype: evidence\n"
                       "client: SecretClient\nengagement: e9\n---\n\nOutside.\n")
    link = lib / "ClientA" / "e1" / "evidence" / "sneaky.md"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside)
    reg = json.loads((lib / "registry.json").read_text())
    reg["decks"]["sneaky"] = {"id": "sneaky", "title": "Sneaky", "type": "evidence",
                              "markdown_path": "ClientA/e1/evidence/sneaky.md",
                              "deck_dir": "ClientA/e1/evidence", "client": "ClientA",
                              "engagement": "e1", "review_status": "active", "modified": "2026-07-01"}
    (lib / "registry.json").write_text(json.dumps(reg))


def test_add_target_symlink_escape_is_path_escape_no_leak(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    _register_symlinked_target(lib, tmp_path)
    before = (lib / A_SRC).read_bytes()
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "sneaky", relation="draws_from", reason="r")
    assert ei.value.code == "path_escape"
    # No target metadata leaked; refused before any mutation.
    assert "SecretClient" not in ei.value.message and "Secret Title" not in ei.value.message
    assert (lib / A_SRC).read_bytes() == before


def test_add_missing_target_document_is_frontmatter_corrupt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    reg = json.loads((lib / "registry.json").read_text())
    reg["decks"]["ghost"] = {"id": "ghost", "title": "Ghost", "type": "evidence",
                             "markdown_path": "ClientA/e1/evidence/ghost.md",
                             "deck_dir": "ClientA/e1/evidence", "client": "ClientA",
                             "engagement": "e1", "review_status": "active", "modified": "2026-07-01"}
    (lib / "registry.json").write_text(json.dumps(reg))
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ghost", relation="draws_from", reason="r")
    assert ei.value.code == "frontmatter_corrupt"


def test_add_target_id_mismatch_is_frontmatter_corrupt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    # ev_same file exists; corrupt its frontmatter id so it disagrees with the registry.
    _note(lib, "ClientA/e1/evidence/ev_same.md",
          {"id": "WRONG_ID", "title": "Ev Same", "type": "evidence", "client": "ClientA",
           "engagement": "e1", "review_status": "active", "modified": "2026-07-01"})
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "frontmatter_corrupt"


# --------------------------------------------------------------------------- #
# Corrective pass 3 (PR #97): unreadable / invalid-UTF-8 frontmatter
# --------------------------------------------------------------------------- #

def _register_target(lib, did, rel, **over):
    reg = json.loads((lib / "registry.json").read_text())
    e = {"id": did, "title": did, "type": "evidence", "markdown_path": rel,
         "deck_dir": str(Path(rel).parent), "client": "ClientA", "engagement": "e1",
         "review_status": "active", "modified": "2026-07-01"}
    e.update(over)
    reg["decks"][did] = e
    (lib / "registry.json").write_text(json.dumps(reg))


def test_add_target_invalid_utf8_is_frontmatter_corrupt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    bad = lib / "ClientA" / "e1" / "evidence" / "badutf.md"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"---\nid: badutf\ntype: evidence\nclient: ClientA\n"
                    b"engagement: e1\n---\n\n\xff\xfe secret invalid bytes\n")
    _register_target(lib, "badutf", "ClientA/e1/evidence/badutf.md")
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "badutf", relation="draws_from", reason="r")
    assert ei.value.code == "frontmatter_corrupt"
    assert str(lib) not in ei.value.message and "secret invalid bytes" not in ei.value.message


def test_add_source_invalid_utf8_is_frontmatter_corrupt(tmp_path):
    cfg, _, lib = build_library(tmp_path)
    (lib / A_SRC).write_bytes(b"---\nid: a_src\ntype: analysis\nclient: ClientA\n"
                              b"engagement: e1\n---\n\n\xff\xfe invalid\n")
    with pytest.raises(CaptureError) as ei:
        capture.add_relationship(cfg, "a_src", "ev_same", relation="draws_from", reason="r")
    assert ei.value.code == "frontmatter_corrupt"
    assert str(lib) not in ei.value.message


def test_cli_add_target_invalid_utf8_json_one_envelope(tmp_path):
    cfg, cfg_path, lib = build_library(tmp_path)
    bad = lib / "ClientA" / "e1" / "evidence" / "badutf.md"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"---\nid: badutf\ntype: evidence\nclient: ClientA\nengagement: e1\n---\n\n\xff\xfe\n")
    _register_target(lib, "badutf", "ClientA/e1/evidence/badutf.md")
    r = _run(cfg_path, "links", "add", "a_src", "badutf", "--relation", "draws_from",
             "--reason", "r", "--json")
    assert r.exit_code == 1
    env = json.loads(r.output)
    assert env["ok"] is False and env["error"]["code"] == "frontmatter_corrupt"
    assert "Traceback" not in r.output and "Traceback" not in r.stderr
    assert r.stderr.strip() == ""
