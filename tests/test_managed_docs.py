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
