"""Tests for the shared managed-document creation core."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from folio.config import FolioConfig
from folio.deliverable_docs import create_deliverable_document
from folio.envelope import CaptureError


def _cfg(tmp_path: Path):
    lib = tmp_path / "library"
    lib.mkdir(parents=True)
    cfg_path = tmp_path / "folio.yaml"
    cfg_path.write_text(yaml.dump({"library_root": str(lib)}))
    return FolioConfig.load(cfg_path), lib


def test_registry_corrupt_is_rebuilt_for_init(tmp_path):
    """Init recovers a corrupt registry (rebuild inside the lock), unlike link
    mutations which refuse."""
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text("{ not json ]")
    # No targets -> no target validation; creation should succeed after rebuild.
    res = create_deliverable_document(cfg, subtype="memo", title="Recover", client="ClientA",
                                      engagement="e1")
    assert res.changed
    reg = json.loads((lib / "registry.json").read_text())
    assert res.doc_id in reg["decks"]


def test_lock_spans_creation(tmp_path):
    from folio.lock import library_lock
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": {}}))
    with library_lock(lib.resolve(), "held"):
        with pytest.raises(CaptureError) as ei:
            create_deliverable_document(cfg, subtype="memo", title="X", client="ClientA", engagement="e1")
    assert ei.value.code == "lock_unavailable"


def test_rollback_unlinks_created_doc_on_registry_failure(tmp_path, monkeypatch):
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": {}}))
    from folio.tracking import registry as registry_mod

    calls = {"n": 0}
    real_save = registry_mod.save_registry

    def flaky_save(path, data):
        # First save (any corrupt-rebuild) allowed; the creation save fails.
        calls["n"] += 1
        raise OSError("disk full")

    monkeypatch.setattr(registry_mod, "save_registry", flaky_save)
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="memo", title="Rollback", client="ClientA", engagement="e1")
    assert ei.value.code == "write_failed"
    # The created document was unlinked; no orphan file remains.
    assert not any(lib.rglob("*deliverable*/*.md"))


def _seed_targets(lib):
    import json
    def note(rel, fm):
        p = lib / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")
    note("ClientA/e1/evidence/ev.md", {"id": "ev", "title": "Ev", "type": "evidence",
         "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"})
    note("ClientA/e2/evidence/ce.md", {"id": "ce", "title": "CE", "type": "evidence",
         "client": "ClientA", "engagement": "e2", "review_status": "active", "modified": "2026-07-01"})
    note("ClientB/e9/evidence/x.md", {"id": "xc", "title": "X", "type": "evidence",
         "client": "ClientB", "engagement": "e9", "review_status": "active", "modified": "2026-07-01"})
    decks = {
        "ev": {"id": "ev", "title": "Ev", "markdown_path": "ClientA/e1/evidence/ev.md",
               "deck_dir": "ClientA/e1/evidence", "type": "evidence", "client": "ClientA",
               "engagement": "e1", "review_status": "active", "modified": "2026-07-01"},
        "ce": {"id": "ce", "title": "CE", "markdown_path": "ClientA/e2/evidence/ce.md",
               "deck_dir": "ClientA/e2/evidence", "type": "evidence", "client": "ClientA",
               "engagement": "e2", "review_status": "active", "modified": "2026-07-01"},
        "xc": {"id": "xc", "title": "X", "markdown_path": "ClientB/e9/evidence/x.md",
               "deck_dir": "ClientB/e9/evidence", "type": "evidence", "client": "ClientB",
               "engagement": "e9", "review_status": "active", "modified": "2026-07-01"},
    }
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": decks}))


def test_analysis_init_refuses_cross_client_target(tmp_path):
    from folio.analysis_docs import create_analysis_document
    cfg, lib = _cfg(tmp_path)
    _seed_targets(lib)
    # create_analysis_document maps CaptureError scope refusals to ValueError.
    with pytest.raises(ValueError) as ei:
        create_analysis_document(cfg, subtype="synthesis", title="Bad", client="ClientA",
                                 engagement="e1", draws_from=["xc"])
    assert "cross-client" in str(ei.value).lower()
    assert "ClientB" not in str(ei.value)


def test_init_refuses_cross_engagement_target_with_redirect(tmp_path):
    cfg, lib = _cfg(tmp_path)
    _seed_targets(lib)
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="X", client="ClientA",
                                    engagement="e1", draws_from=["ce"])
    assert ei.value.code == "cross_engagement_requires_opt_in"
    assert "folio links add --cross-engagement" in ei.value.message


# --------------------------------------------------------------------------- #
# Corrective pass (PR #97): missing/corrupt registry, fail-closed target,
# transactional recovery, complete path rollback
# --------------------------------------------------------------------------- #

from folio.output.diagram_notes import _parse_frontmatter_from_content  # noqa: E402


def _doc(lib, rel, fm):
    p = lib / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")


def _valid_empty_registry(lib):
    (lib / "registry.json").write_text(json.dumps(
        {"_schema_version": 2, "updated_at": "x", "decks": {}}))


def test_init_missing_registry_populated_rebuilds_all_plus_new(tmp_path):
    cfg, lib = _cfg(tmp_path)
    _doc(lib, "ClientA/e1/context/ctx1.md", {"id": "ctx1", "title": "C1", "type": "context",
         "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"})
    _doc(lib, "ClientA/e1/analysis/synthesis/an1.md", {"id": "an1", "title": "A1",
         "type": "analysis", "subtype": "synthesis", "client": "ClientA", "engagement": "e1",
         "review_status": "active", "modified": "2026-07-01"})
    assert not (lib / "registry.json").exists()
    res = create_deliverable_document(cfg, subtype="deck", title="Deck", client="ClientA", engagement="e1")
    decks = json.loads((lib / "registry.json").read_text())["decks"]
    assert "ctx1" in decks and "an1" in decks          # pre-existing rebuilt
    assert res.doc_id in decks                          # new entry
    assert decks[res.doc_id]["type"] == "deliverable"


def test_init_missing_registry_empty_succeeds(tmp_path):
    cfg, lib = _cfg(tmp_path)
    assert not (lib / "registry.json").exists()
    res = create_deliverable_document(cfg, subtype="memo", title="M", client="ClientA", engagement="e1")
    decks = json.loads((lib / "registry.json").read_text())["decks"]
    assert list(decks) == [res.doc_id]


def test_init_target_symlink_escape_is_path_escape(tmp_path):
    cfg, lib = _cfg(tmp_path)
    outside = tmp_path / "outside" / "secret.md"
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_text("---\nid: secret\ntitle: Secret Title\ntype: evidence\n"
                       "client: SecretClient\nengagement: e9\n---\n\nOutside.\n")
    link = lib / "ClientA" / "e1" / "evidence" / "sneaky.md"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside)
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": {
        "sneaky": {"id": "sneaky", "title": "Sneaky", "type": "evidence",
                   "markdown_path": "ClientA/e1/evidence/sneaky.md", "deck_dir": "ClientA/e1/evidence",
                   "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"}}}))
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="D", client="ClientA",
                                    engagement="e1", draws_from=["sneaky"])
    assert ei.value.code == "path_escape"
    assert "SecretClient" not in ei.value.message and "Secret Title" not in ei.value.message


def test_init_missing_target_document_is_frontmatter_corrupt(tmp_path):
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": {
        "ghost": {"id": "ghost", "title": "G", "type": "evidence",
                  "markdown_path": "ClientA/e1/evidence/ghost.md", "deck_dir": "ClientA/e1/evidence",
                  "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"}}}))
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="D", client="ClientA",
                                    engagement="e1", draws_from=["ghost"])
    assert ei.value.code == "frontmatter_corrupt"


def test_init_target_id_mismatch_is_frontmatter_corrupt(tmp_path):
    cfg, lib = _cfg(tmp_path)
    _doc(lib, "ClientA/e1/evidence/ev.md", {"id": "WRONG", "title": "Ev", "type": "evidence",
         "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"})
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": {
        "ev": {"id": "ev", "title": "Ev", "type": "evidence", "markdown_path": "ClientA/e1/evidence/ev.md",
               "deck_dir": "ClientA/e1/evidence", "client": "ClientA", "engagement": "e1",
               "review_status": "active", "modified": "2026-07-01"}}}))
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="D", client="ClientA",
                                    engagement="e1", draws_from=["ev"])
    assert ei.value.code == "frontmatter_corrupt"


def test_init_corrupt_registry_invalid_target_preserves_bytes(tmp_path):
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text("{ not valid json ]")
    before = (lib / "registry.json").read_bytes()
    with pytest.raises(ValueError, match="Unknown input document"):
        create_deliverable_document(cfg, subtype="deck", title="D", client="ClientA",
                                    engagement="e1", draws_from=["ghost"])
    assert (lib / "registry.json").read_bytes() == before     # original bytes untouched
    assert not any(lib.rglob("*.md"))                          # nothing written


def test_init_corrupt_registry_save_failure_is_write_failed(tmp_path, monkeypatch):
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text("{ not valid json ]")
    from folio.tracking import registry as registry_mod
    monkeypatch.setattr(registry_mod, "save_registry",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(CaptureError) as ei:      # structured, not a raw OSError
        create_deliverable_document(cfg, subtype="memo", title="M", client="ClientA", engagement="e1")
    assert ei.value.code == "write_failed"


def test_init_registry_failure_after_doc_rolls_back_doc_and_created_dirs(tmp_path, monkeypatch):
    cfg, lib = _cfg(tmp_path)
    _valid_empty_registry(lib)
    from folio.tracking import registry as registry_mod
    monkeypatch.setattr(registry_mod, "save_registry",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="Nested", client="NewClient", engagement="NewEng")
    assert ei.value.code == "write_failed" and ei.value.extra.get("recovery") == "rolled_back"
    assert not any(lib.rglob("*.md"))                          # doc removed
    assert [p for p in lib.iterdir() if p.is_dir()] == []      # every created dir removed


def test_init_preexisting_dirs_untouched_on_rollback(tmp_path, monkeypatch):
    cfg, lib = _cfg(tmp_path)
    _valid_empty_registry(lib)
    preexisting = lib / "existing"
    preexisting.mkdir()
    (preexisting / "keep.txt").write_text("keep")
    from folio.tracking import registry as registry_mod
    monkeypatch.setattr(registry_mod, "save_registry",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(CaptureError):
        create_deliverable_document(cfg, subtype="deck", title="D", client="ClientA",
                                    engagement="e1", target=preexisting / "sub")
    assert preexisting.exists() and (preexisting / "keep.txt").exists()  # pre-existing kept
    assert not (preexisting / "sub").exists()                            # created child removed


def test_cli_init_corrupt_registry_invalid_target_json_one_envelope(tmp_path):
    from click.testing import CliRunner
    from folio.cli import cli
    cfg, lib = _cfg(tmp_path)
    (lib / "registry.json").write_text("{ not valid json ]")
    cfg_path = tmp_path / "folio.yaml"
    r = CliRunner().invoke(cli, ["--config", str(cfg_path), "deliverable", "init", "deck",
                                 "--title", "D", "--client", "ClientA", "--engagement", "e1",
                                 "--draws-from", "ghost", "--json"])
    assert r.exit_code == 1
    env = json.loads(r.output)
    assert env["ok"] is False and env["error"]["code"] == "target_not_found"
    assert "Traceback" not in r.output and "Traceback" not in r.stderr
    assert r.stderr.strip() == ""


# --------------------------------------------------------------------------- #
# Corrective pass 3 (PR #97): invalid-UTF-8 target, dir-creation failure,
# truthful rollback (manual_required)
# --------------------------------------------------------------------------- #

def test_init_target_invalid_utf8_is_frontmatter_corrupt(tmp_path):
    cfg, lib = _cfg(tmp_path)
    bad = lib / "ClientA/e1/evidence/badutf.md"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"---\nid: badutf\ntype: evidence\nclient: ClientA\n"
                    b"engagement: e1\n---\n\n\xff\xfe invalid\n")
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": {
        "badutf": {"id": "badutf", "title": "B", "type": "evidence",
                   "markdown_path": "ClientA/e1/evidence/badutf.md", "deck_dir": "ClientA/e1/evidence",
                   "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"}}}))
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="D", client="ClientA",
                                    engagement="e1", draws_from=["badutf"])
    assert ei.value.code == "frontmatter_corrupt"
    assert str(lib) not in ei.value.message


def test_init_parent_is_regular_file_is_write_failed_rolled_back(tmp_path):
    from folio.naming import sanitize_token
    cfg, lib = _cfg(tmp_path)
    _valid_empty_registry(lib)
    blocker = lib / sanitize_token("Blocker")     # a regular file where a dir is expected
    blocker.write_text("i am a file, not a directory")
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="D", client="Blocker", engagement="e1")
    assert ei.value.code == "write_failed"
    assert ei.value.extra.get("recovery") == "rolled_back"
    assert blocker.is_file() and blocker.read_text() == "i am a file, not a directory"  # untouched
    assert not any(lib.rglob("*.md"))


def test_cli_init_parent_is_regular_file_json_one_envelope(tmp_path):
    from click.testing import CliRunner
    from folio.cli import cli
    from folio.naming import sanitize_token
    cfg, lib = _cfg(tmp_path)
    _valid_empty_registry(lib)
    (lib / sanitize_token("Blocker")).write_text("file")
    r = CliRunner().invoke(cli, ["--config", str(tmp_path / "folio.yaml"), "deliverable", "init",
                                 "deck", "--title", "D", "--client", "Blocker", "--engagement", "e1", "--json"])
    assert r.exit_code == 1
    env = json.loads(r.output)
    assert env["ok"] is False and env["error"]["code"] == "write_failed"
    assert "Traceback" not in r.output and "Traceback" not in r.stderr
    assert r.stderr.strip() == ""


def test_init_rmdir_failure_reports_manual_required(tmp_path, monkeypatch):
    from pathlib import Path as _P
    cfg, lib = _cfg(tmp_path)
    _valid_empty_registry(lib)
    from folio.tracking import registry as registry_mod
    monkeypatch.setattr(registry_mod, "save_registry",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    monkeypatch.setattr(_P, "rmdir",
                        lambda self: (_ for _ in ()).throw(OSError("rmdir blocked")))
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="Nested", client="NewClient", engagement="NewEng")
    assert ei.value.code == "write_failed"
    assert ei.value.extra.get("recovery") == "manual_required"
