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
