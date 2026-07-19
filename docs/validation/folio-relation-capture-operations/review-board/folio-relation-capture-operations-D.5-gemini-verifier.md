---
id: folio-relation-capture-operations-D.5-gemini-verifier
deliverable_id: folio-relation-capture-operations
phase: D.5
role: verifier
family: claude-sonnet
assigned_family: gemini
actual_family: claude-sonnet
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Gemini/Google) blocked by route profile; ran claude-sonnet"
canonical_p3_evidence: false
evidence_cap: static-inspection
advisory_only: true
status: completed
evidence_labels_used: [static-inspection]
---

> ⚠️ Provider-limited fallback artifact (advisory-only, static-inspection; non-canonical P3 evidence). Independent Claude-family session; external-provider diversity harness-blocked. Does NOT count toward verifier participation and does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Verifier (advisory) — folio-relation-capture-operations / D.5 (assigned gemini)

## Static checks

### 1. D.3 "Preserved blockers" empty + D-1 fix present

`docs/validation/folio-relation-capture-operations/folio-relation-capture-operations_D.3_canonical_verdict.md`
§"Preserved blockers" reads verbatim: "None — all D.1/D.2 blockers are closed
by the D.4 fixes." Confirmed empty.

Read `folio/link_authoring.py:248-288`
(`recompute_graph_input_fingerprint`). The D-1 blocker (a raw `TypeError` on a
present-but-malformed registry row crashing `links add/remove` and both init
commands) is fixed: for each canonical target the function looks up
`decks.get(t)`, skips it with `continue` if the row is not a `dict` ("dangling
/ malformed row -> treat as unresolvable (defensive)"), and additionally wraps
`entry_from_dict(row)` in `try/except (TypeError, ValueError, KeyError):
continue` ("partially-malformed registry row -> skip, never crash"). No raw
exception can propagate from this path. Confirmed the two named regression
tests exist and pass: `tests/test_link_authoring.py::test_recompute_tolerates_malformed_registry_row`
(line 87) and `tests/test_capture.py::test_add_malformed_remaining_row_does_not_crash_json`
(line 429). Ran both files plus the wider capture/link/managed-doc/graph-query
suites directly: `.venv/bin/python -m pytest tests/test_link_authoring.py
tests/test_graph_queries.py tests/test_graph_queries_unit.py tests/test_capture.py
tests/test_managed_docs.py -q` → `119 passed`. Also ran the full
credential-free suite: `.venv/bin/python -m pytest -q -k "not
requires_credentials"` → `2618 passed, 5 skipped`, matching the count the D.3
verdict claims for "after D.4."

### 2. Spec documents the 1.0 → 1.1 extension only in the NEW spec; historical v1.7.0 spec untouched

`docs/specs/folio_relation_capture_operations_spec.md` §9.4 ("Schema version")
states the extension explicitly: "Graph JSON `schema_version` advances `1.0` →
`1.1`" and "The historical v1.7.0 spec is **not** rewritten. This spec
documents the extension." §2 (Non-goals, frozen) independently repeats: "The
released `v1.7.0` tag and artifacts are not altered, and the historical
v1.7.0 spec is not rewritten to imply it shipped the fourth origin class."

Verified by diff, not just by prose claim: `git diff main --stat` (full
working-tree diff on this branch) touches
`docs/specs/folio_relation_capture_operations_spec.md` (new file, +619) but
does **not** touch `docs/specs/v1.7.0_folio_document_graph_operations_spec.md`
or `docs/specs/v1.7.0_folio_document_graph_operations_implementation_prompt.md`
— neither appears anywhere in the diff stat. Confirmed the schema extension
lives exclusively in the new relation-capture-operations spec.

### 3. `graph_queries.py` SCHEMA_VERSION and `_edge_view` identity-only authorship

`folio/graph_queries.py:30` — `SCHEMA_VERSION = "1.1"` (diff vs `main` shows
`-SCHEMA_VERSION = "1.0"` / `+SCHEMA_VERSION = "1.1"`). Used at line 110
(`"schema_version": SCHEMA_VERSION`) in the graph-query envelope.

`_edge_view` (`folio/graph_queries.py:326-360`) adds `"authorship":
edge.authorship` to the emitted edge dict. `edge.authorship` is populated in
`graph_projection.build_projection` from `_classify_origin`'s second return
value, which in turn comes from `_authorship_index(fm)`
(`folio/graph_projection.py:208-238`). That index stores, per matching
`(relation, target_id)`, only `relationship_id`, `relation`, `target_id`,
`authoring_source` — the docstring states it explicitly: "Retains identity
fields only — excludes volatile `authored_at` and `rationale`." Confirmed
identity-only.

### 4. Four-origin precedence in `_classify_origin` vs spec §9.2; fixture/corpus purity

`folio/graph_projection.py:361-388` (`_classify_origin`) implements, in order:
(1) `authored is not None` → `operator_authored`; (2) `source_is_digest and
relation == "draws_from"` → `digest_aggregation`; (3) `confirmed is not None`
→ `proposal_promoted`; (4) else → `legacy_or_unattributed`. This is a literal
match for spec §9.2's four-step precedence list, including the explicit
"authorship outranks digest" rule (spec §9.2 closing sentence; code comment
"Authorship OUTRANKS digest" at line 374 and exercised by
`tests/test_graph_queries_unit.py::test_four_way_origin_precedence`, where
`authored_digest` — a digest-subtype source with an authorship receipt —
classifies `operator_authored` while `dig_auto` — same digest subtype, no
receipt — classifies `digest_aggregation`).

Fixture/corpus purity: `tests/test_graph_queries_unit.py::test_three_origin_classes`
(line 141) constructs its three fixture documents (`promoted`, `dig`,
`legacy`) using only `confirmed_relationships` and a bare `subtype: digest`
frontmatter field — no `authored_relationships` key appears anywhere in that
fixture's `llm_metadata`. Separately,
`tests/test_graph_queries.py::test_frozen_gold_corpus_has_no_authorship_receipts`
(line 435) asserts, over every `.md` file in `build_gold_corpus(tmp_path)`,
that the literal string `"authored_relationships"` is absent — a direct
regression guard on the "classification unchanged" claim. Both tests pass
(confirmed in the suite run above).

### 5. No absolute paths / PII / rationale / timestamps in graph JSON authorship

Static read of `_authorship_index` (`folio/graph_projection.py:208-238`)
confirms the per-edge dict written into `authorship` contains exactly four
keys — `relationship_id`, `relation`, `target_id`, `authoring_source` — none
of which is a path, a personal identifier, `rationale`, or `authored_at`.
`link_authoring.py`'s module docstring independently states the invariant:
"No operator names, machine usernames, or other personal identity are ever
stored." `_edge_view` (`folio/graph_queries.py:326-360`) passes `edge.authorship`
through unchanged — no additional fields are joined in at render time. No
`resolve()`/absolute-path value is written into any graph-JSON field in
`graph_queries.py` or `graph_projection.py`; the only `Path.resolve()` call
(`graph_queries.py:151`, `library_root = config.library_root.resolve()`) is
used solely as an internal filesystem root for reads/containment checks and is
never serialized. `rel_path` fields carry registry `markdown_path`, which is
documented as "relative to library_root" (`folio/tracking/registry.py:61`) —
confirmed not absolute.

## Verdict

**PASS.** All five commanded static checks hold: the D.3 "Preserved blockers"
section is empty and the D-1 guard (per-target `entry_from_dict` try/except,
never raising) is present and regression-tested in `folio/link_authoring.py`;
the graph schema 1.0→1.1 extension is documented exclusively in the new
`folio_relation_capture_operations_spec.md` (§9.4, §2) with the historical
v1.7.0 spec absent from the branch diff; `graph_queries.SCHEMA_VERSION ==
"1.1"` and `_edge_view` exposes only the identity-only `authorship` object;
`graph_projection._classify_origin`'s four-step precedence is a literal match
for spec §9.2 (authorship outranks digest, confirmed the outranking case via
`test_four_way_origin_precedence`), and neither the three-origin fixture nor
the frozen gold corpus carries any `authored_relationships` receipt (guarded
by a dedicated regression test); and the authorship identity index/edge view
expose no absolute paths, personal identity, rationale, or timestamps. This is
an advisory, static-inspection-only substitute for the route-blocked Gemini
verifier seat: it provides no cross-provider independence, does not count
toward verifier participation, and does not certify strict P3. Draft PR
remains subject to maintainer review.
