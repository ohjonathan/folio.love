"""Unit tests for the pure authorship-receipt primitives."""

from __future__ import annotations

from folio import link_authoring as la


def test_mint_relationship_id_stable_and_prefixed():
    a = la.mint_relationship_id("s", "draws_from", "t", "folio links add")
    b = la.mint_relationship_id("s", "draws_from", "t", "folio links add")
    assert a == b and a.startswith("sha256:")
    assert a != la.mint_relationship_id("s", "depends_on", "t", "folio links add")


def test_mint_relationship_id_non_ascii_stable():
    # Frozen serialization uses ensure_ascii=False; must not raise and must be stable.
    a = la.mint_relationship_id("sÜ", "draws_from", "té", "folio links add")
    assert a == la.mint_relationship_id("sÜ", "draws_from", "té", "folio links add")


def test_upsert_authored_sorted_by_relationship_id():
    fm = {}
    la.upsert_authored_record(fm, source_id="s", relation="draws_from", target_id="z",
                              authoring_source="folio links add", rationale="r", now_iso="t")
    la.upsert_authored_record(fm, source_id="s", relation="depends_on", target_id="a",
                              authoring_source="folio links add", rationale="r", now_iso="t")
    recs = fm["_llm_metadata"]["links"]["authored_relationships"]
    ids = [r["relationship_id"] for r in recs]
    assert ids == sorted(ids)


def test_upsert_authored_idempotent_same_edge():
    fm = {}
    la.upsert_authored_record(fm, source_id="s", relation="draws_from", target_id="t",
                              authoring_source="folio links add", rationale="one", now_iso="t1")
    la.upsert_authored_record(fm, source_id="s", relation="draws_from", target_id="t",
                              authoring_source="folio links add", rationale="two", now_iso="t2")
    recs = fm["_llm_metadata"]["links"]["authored_relationships"]
    assert len(recs) == 1 and recs[0]["rationale"] == "two"


def test_remove_authored_scoped_by_relation_and_target():
    fm = {}
    for rel in ("draws_from", "depends_on"):
        la.upsert_authored_record(fm, source_id="s", relation=rel, target_id="t",
                                  authoring_source="folio links add", rationale="r", now_iso="t")
    removed = la.remove_authored_records(fm, "draws_from", "t")
    assert len(removed) == 1
    remaining = fm["_llm_metadata"]["links"]["authored_relationships"]
    assert [r["relation"] for r in remaining] == ["depends_on"]


def test_compute_previous_origin_precedence():
    fm_authored = {}
    la.upsert_authored_record(fm_authored, source_id="s", relation="draws_from", target_id="t",
                              authoring_source="folio links add", rationale="r", now_iso="t")
    assert la.compute_previous_origin(fm_authored, source_is_digest=False,
                                      relation="draws_from", target_id="t") == "operator_authored"
    # digest draws_from without authored receipt
    assert la.compute_previous_origin({}, source_is_digest=True,
                                      relation="draws_from", target_id="t") == "digest_aggregation"
    # nothing
    assert la.compute_previous_origin({}, source_is_digest=False,
                                      relation="draws_from", target_id="t") == "legacy_or_unattributed"


def test_append_removed_reuses_prior_id_and_orders():
    fm = {}
    la.append_removed_record(fm, source_id="s", relation="draws_from", target_id="t",
                             removal_source="folio links remove", rationale="r",
                             previous_origin="operator_authored", now_iso="2026-01-02",
                             prior_relationship_id="sha256:PRIOR")
    la.append_removed_record(fm, source_id="s", relation="depends_on", target_id="t",
                             removal_source="folio links remove", rationale="r",
                             previous_origin="legacy_or_unattributed", now_iso="2026-01-01")
    removed = fm["_llm_metadata"]["links"]["removed_relationships"]
    assert removed[0]["removed_at"] == "2026-01-01"  # sorted by removed_at
    assert any(r["relationship_id"] == "sha256:PRIOR" for r in removed)


def test_recompute_fingerprint_prunes_when_empty():
    fm = {"_llm_metadata": {"graph": {"input_fingerprint": "sha256:old"}}}
    la.recompute_graph_input_fingerprint(fm, {"decks": {}})
    assert "graph" not in fm.get("_llm_metadata", {})


def test_recompute_tolerates_malformed_registry_row():
    # A present-but-malformed registry row (missing required RegistryEntry
    # fields) must be skipped, never crash with a raw TypeError.
    fm = {"draws_from": ["good", "bad"]}
    reg = {"decks": {
        "good": {"id": "good", "title": "Good", "markdown_path": "g.md", "deck_dir": "",
                 "type": "evidence", "modified": "2026-01-01"},
        "bad": {"id": "bad"},  # missing markdown_path/title/deck_dir
    }}
    la.recompute_graph_input_fingerprint(fm, reg)  # must not raise
    assert fm["_llm_metadata"]["graph"]["input_fingerprint"].startswith("sha256:")


def test_recompute_fingerprint_scalar_safe():
    # A legacy scalar draws_from must not be character-split.
    fm = {"draws_from": "onlytarget"}
    reg = {"decks": {"onlytarget": {"id": "onlytarget", "title": "Only", "markdown_path": "x.md",
                                    "deck_dir": "", "type": "evidence", "modified": "2026-01-01"}}}
    la.recompute_graph_input_fingerprint(fm, reg)
    assert fm["_llm_metadata"]["graph"]["input_fingerprint"].startswith("sha256:")
