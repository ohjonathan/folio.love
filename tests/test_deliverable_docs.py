"""Tests for `folio deliverable init` and the managed deliverable creator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from folio.cli import cli
from folio.config import FolioConfig
from folio.deliverable_docs import create_deliverable_document
from folio.envelope import CaptureError
from folio.output.diagram_notes import _parse_frontmatter_from_content


def _cfg(tmp_path: Path):
    lib = tmp_path / "library"
    lib.mkdir(parents=True)
    cfg_path = tmp_path / "folio.yaml"
    cfg_path.write_text(yaml.dump({"library_root": str(lib)}))
    return FolioConfig.load(cfg_path), cfg_path, lib


def _seed(lib: Path):
    def note(rel, fm):
        p = lib / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\n" + yaml.dump(fm, sort_keys=False) + "---\n\nBody.\n")
    decks = {
        "ev1": {"id": "ev1", "title": "Ev1", "markdown_path": "ClientA/e1/evidence/ev1.md",
                "deck_dir": "ClientA/e1/evidence", "type": "evidence", "client": "ClientA",
                "engagement": "e1", "review_status": "active", "modified": "2026-07-01"},
        "xclient": {"id": "xclient", "title": "X", "markdown_path": "ClientB/e9/evidence/x.md",
                    "deck_dir": "ClientB/e9/evidence", "type": "evidence", "client": "ClientB",
                    "engagement": "e9", "review_status": "active", "modified": "2026-07-01"},
    }
    note("ClientA/e1/evidence/ev1.md", {"id": "ev1", "title": "Ev1", "type": "evidence",
         "client": "ClientA", "engagement": "e1", "review_status": "active", "modified": "2026-07-01"})
    note("ClientB/e9/evidence/x.md", {"id": "xclient", "title": "X", "type": "evidence",
         "client": "ClientB", "engagement": "e9", "review_status": "active", "modified": "2026-07-01"})
    (lib / "registry.json").write_text(json.dumps({"_schema_version": 2, "updated_at": "x", "decks": decks}))


def _fm(path: Path) -> dict:
    return _parse_frontmatter_from_content(path.read_text(encoding="utf-8"))


def test_create_deliverable_sourceless_row_and_metadata(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    res = create_deliverable_document(cfg, subtype="deck", title="Final Deck", client="ClientA",
                                      engagement="e1", draws_from=["ev1"])
    fm = _fm(res.output_path)
    assert fm["type"] == "deliverable" and fm["subtype"] == "deck"
    assert fm["status"] == "active" and fm["curation_level"] == "L1"
    assert fm["review_status"] == "flagged"
    assert fm["review_flags"] == ["deliverable_requires_review"]
    assert fm["authority"] == "captured"
    assert fm["draws_from"] == ["ev1"]
    rec = fm["_llm_metadata"]["links"]["authored_relationships"]
    assert rec[0]["authoring_source"] == "folio deliverable init"
    assert "input_fingerprint" in fm["_llm_metadata"]["graph"]
    reg = json.loads((lib / "registry.json").read_text())
    row = reg["decks"][res.doc_id]
    assert row["type"] == "deliverable" and "source_relative_path" not in row


def test_deliverable_authority_default_and_override(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    d = create_deliverable_document(cfg, subtype="memo", title="M1", client="ClientA", engagement="e1")
    assert _fm(d.output_path)["authority"] == "captured"
    d2 = create_deliverable_document(cfg, subtype="memo", title="M2", client="ClientA",
                                     engagement="e1", authority="decided")
    assert _fm(d2.output_path)["authority"] == "decided"


def test_deliverable_scaffold_is_draft(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    d = create_deliverable_document(cfg, subtype="recommendation", title="R", client="ClientA", engagement="e1")
    body = d.output_path.read_text(encoding="utf-8").split("---", 2)[2]
    assert "DRAFT deliverable scaffold" in body
    assert "not approved" in body.lower()


def test_deliverable_validates_targets_before_write(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    with pytest.raises(ValueError, match="Unknown input document"):
        create_deliverable_document(cfg, subtype="deck", title="Bad", client="ClientA",
                                    engagement="e1", draws_from=["ghost"])
    # nothing created
    reg = json.loads((lib / "registry.json").read_text())
    assert all(v["type"] != "deliverable" for v in reg["decks"].values())


def test_deliverable_refuses_cross_client_target(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="Bad", client="ClientA",
                                    engagement="e1", draws_from=["xclient"])
    assert ei.value.code == "cross_client_forbidden"
    assert "ClientB" not in ei.value.message


def test_deliverable_collision_refused(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    create_deliverable_document(cfg, subtype="deck", title="Dup", client="ClientA", engagement="e1")
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="Dup", client="ClientA", engagement="e1")
    assert ei.value.code == "document_exists"


def test_deliverable_refuses_target_path_escape(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    with pytest.raises(CaptureError) as ei:
        create_deliverable_document(cfg, subtype="deck", title="Esc", client="ClientA",
                                    engagement="e1", target=tmp_path / "outside")
    assert ei.value.code == "path_escape"


def test_deliverable_cli_json(tmp_path):
    cfg, cfg_path, lib = _cfg(tmp_path)
    _seed(lib)
    r = CliRunner().invoke(cli, ["--config", str(cfg_path), "deliverable", "init", "model",
                                 "--title", "Model", "--client", "ClientA", "--engagement", "e1",
                                 "--json"])
    assert r.exit_code == 0
    env = json.loads(r.output)
    assert env["command"] == "deliverable.init" and env["ok"] is True
    assert env["result"]["review_status"] == "flagged"
    assert "--include-flagged" in env["result"]["flagged_note"]
    assert not env["result"]["output_path"].startswith("/")


def test_deliverable_bad_subtype_exit_2(tmp_path):
    cfg, cfg_path, lib = _cfg(tmp_path)
    _seed(lib)
    r = CliRunner().invoke(cli, ["--config", str(cfg_path), "deliverable", "init", "slidedeck",
                                 "--title", "X", "--client", "ClientA", "--engagement", "e1"])
    assert r.exit_code == 2


def test_rebuild_registry_discovers_sourceless_deliverable(tmp_path):
    cfg, _, lib = _cfg(tmp_path)
    _seed(lib)
    d = create_deliverable_document(cfg, subtype="deck", title="Keep", client="ClientA", engagement="e1")
    from folio.tracking import registry
    rebuilt = registry.rebuild_registry(lib)
    assert d.doc_id in rebuilt["decks"]
    assert rebuilt["decks"][d.doc_id]["type"] == "deliverable"
