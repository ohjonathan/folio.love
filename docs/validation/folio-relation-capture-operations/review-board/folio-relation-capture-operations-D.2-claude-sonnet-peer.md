---
id: folio-relation-capture-operations-D.2-claude-sonnet-peer
deliverable_id: folio-relation-capture-operations
phase: D.2
role: peer
family: claude-sonnet
assigned_family: claude-sonnet
actual_family: claude-sonnet
provider_limited_fallback: false
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection, direct-run]
---

# Peer review — folio-relation-capture-operations / D.2 / peer

Scope: implementation-correctness review of `agent/relation-capture-operations`
against the frozen spec
(`docs/specs/folio_relation_capture_operations_spec.md`) — a distinct
Claude-family implementation session (claude-opus author). Read the full diff
(`git diff origin/main --stat`, 37 files, +5286/-153) and the new/changed
modules: `folio/capture.py`, `folio/managed_docs.py`, `folio/link_authoring.py`,
`folio/envelope.py`, `folio/deliverable_docs.py`, and the diffs to `cli.py`,
`graph_projection.py`, `graph_queries.py`, `analysis_docs.py`, `links.py`,
`tracking/registry.py`. Ran the full credential-free suite
(`.venv/bin/python -m pytest -q`: **2612 passed, 5 skipped**) plus the targeted
`test_capture.py`/`test_managed_docs.py`/`test_link_authoring.py`/
`test_envelope.py`/`test_deliverable_docs.py`/`test_graph_queries*.py`/
`test_analysis_docs.py` suites individually. Additionally hand-verified three
code paths that have no direct end-to-end test (scalar-safe canonical-list
removal, the `write_failed`/`manual_required` double-fault branch, and
frontmatter-authoritative cross-client redaction) via ad hoc scripts against
the live modules to confirm behavior where coverage was thin.

## Findings

**[CONCERN] Three named §14.1 acceptance scenarios have no end-to-end test, though manual verification shows the implementation itself is correct** — `docs/specs/folio_relation_capture_operations_spec.md` §14.1 explicitly enumerates as required: (a) "init refuses a cross-client target (**both** `analysis init` and `deliverable init`)"; (b) "init refuses a same-client cross-engagement target and directs to `links add --cross-engagement`"; (c) "the `write_failed` double-fault path surfaces a distinct 'manual recovery required' message." None of these three is exercised end-to-end for both required commands / the real failure path:
  - (a) `tests/test_deliverable_docs.py:101` (`test_deliverable_refuses_cross_client_target`) covers `deliverable init`; `tests/test_analysis_docs.py` has no equivalent for `analysis init`, even though it shares the exact same `create_managed_document`/`_classify_init_target` code path (`folio/managed_docs.py:110-149`).
  - (b) No test in `tests/test_analysis_docs.py` or `tests/test_deliverable_docs.py` exercises a same-client, different-engagement `--draws-from`/`--depends-on` target at init and asserts the `cross_engagement_requires_opt_in` code / the `links add --cross-engagement` redirect text (`folio/managed_docs.py:144-149`).
  - (c) `tests/test_envelope.py:33` only asserts that `CaptureError.to_error()` propagates an arbitrary `extra={"recovery": "manual_required"}` dict — it never drives the actual double-fault branch in `folio/capture.py:262-269` (registry save raises **and** the subsequent `_atomic_write_bytes` rollback also raises) or the equivalent in `folio/managed_docs.py:283-293`. I reproduced this branch manually by monkeypatching `registry_mod.save_registry` and `capture._atomic_write_bytes` to both raise `OSError`, and confirmed `CaptureError(code="write_failed", extra={"recovery": "manual_required"})` with the correct "MANUAL RECOVERY REQUIRED" message is raised — so the code is correct, but the delivered suite does not prove it.
  Fix: add the missing `analysis init` cross-client test (mirroring `test_deliverable_refuses_cross_client_target`), a cross-engagement-at-init test for both commands, and a monkeypatch-based double-fault test in `test_capture.py`/`test_managed_docs.py` analogous to `test_atomic_rollback_on_registry_failure` but with the rollback write itself also failing.

**[CONCERN] Scope-gate precedence for a fully-unscoped (no `client` at all), non-`reference` target diverges from a literal reading of frozen spec §6.1 rule 9, with no test pinning the intended behavior** — spec §6.1 rule 9 lists, in order: (1) global-reference allowed, (2) `target.client != source.client` → `cross_client_forbidden`, (3) same-client-no-engagement → context-allowed or `target_unscoped`, (4)/(5) same/different engagement. Read literally, a target with `client` entirely absent (not `type: reference`) satisfies `target.client != source.client` (since `None != "ClientA"`) and would be `cross_client_forbidden` under bullet 2, evaluated before the unscoped-target case in bullet 3 is ever reached. Both write paths instead special-case "no client at all" to `target_unscoped` **ahead of** the cross-client comparison: `folio/capture.py:164-170` (`_classify_add_scope`, "# 2. Unscoped, non-reference target with no client") and the identical structure in `folio/managed_docs.py:110-127` (`_classify_init_target`). This is arguably the more defensible interpretation (you cannot truthfully call an unknown-client target "cross-client"), it is applied consistently across both write paths, and it never leaks target metadata either way. But it is a real deviation from the frozen bullet order as literally written, and `tests/test_capture.py:214` (`test_add_unscoped_target`) only exercises a target that **has** a client (same-client, no engagement, non-context) — the "no client field at all" case is untested and the spec text itself doesn't disambiguate it (§10.3's `target_unscoped` definition is scoped to "same-client no-engagement" targets, not client-less ones). Recommend either amending the spec to state the "no client" precedence explicitly, or adding a test that locks in current (sensible) behavior.

**[NIT] `_read_source_doc`'s ordering for a registry entry missing `markdown_path` entirely doesn't map cleanly onto the frozen `add`/`remove` precedence list** — `folio/capture.py:84-89` raises `frontmatter_corrupt` when `entry.get("markdown_path")` is falsy, before the `path_escape` containment check (spec §6.1 orders `path_escape` as step 3, `frontmatter_corrupt` as step 4, implicitly assuming a `markdown_path` exists to test for escape). This is an unavoidable implementation choice (there's no path to test escape against), not a functional bug, and is not exercised by any test since well-formed registries always carry `markdown_path`. No action required beyond awareness.

## Verified-correct (no issues found)

- **Transaction discipline** (`folio/capture.py:282-453`): the no-op path (idempotency check) runs strictly before lock acquisition and performs no write; a real change acquires `library_lock`, re-reads registry + source frontmatter, and re-evaluates idempotency (and, for `add`, the scope + flagged gates) under the lock — matching spec §7 exactly, including the deliberate narrowing of what is *not* re-checked under lock (`source_type_invalid`/`self_link`/`target_not_found`).
- **Byte-snapshot rollback** (`folio/capture.py:240-275`, `folio/managed_docs.py:264-299`): document write is atomic (tmp+rename via `_atomic_write_text`), registry write follows; on registry failure the document is restored from an exact pre-write byte snapshot via `_atomic_write_bytes`. Verified via `test_atomic_rollback_on_registry_failure` and independently via manual double-fault injection (see CONCERN above).
- **`_classify_origin` (`folio/graph_projection.py:361-393`) vs. write-path `compute_previous_origin` (`folio/link_authoring.py:190-204`)**: both implement the identical spec §9.2 precedence (authored > digest-auto > confirmed > legacy); `tests/test_capture.py:341` and `tests/test_graph_queries_unit.py:176` (`test_four_way_origin_precedence`) both assert agreement, including authorship outranking a digest subtype's own `draws_from`.
- **Scope classification / redact-after-classify**: both `_classify_add_scope` and `_classify_init_target` read target scope from frontmatter (registry as fallback only), and every refusal message echoes only the operator-supplied `target_id` and the source's own scope — never target client/engagement/title. Confirmed by `test_add_cross_client_refused_without_leaking_metadata`, `test_deliverable_refuses_cross_client_target`, and `test_stale_registry_cross_client_is_redacted_by_frontmatter`.
- **Idempotency / no fabrication**: an existing edge short-circuits before any `la.upsert_authored_record`/`la.append_removed_record` call; `test_idempotent_add_of_legacy_edge_does_not_fabricate_receipt` and `test_remove_idempotent_noop_appends_nothing` both assert this directly, including a byte-for-byte unchanged file.
- **Fingerprint recompute** (`folio/link_authoring.py:236-282`): scalar-safe union of current `depends_on`/`draws_from`, defensive against dangling targets (filters to registry-present ids before hashing), and prunes `input_fingerprint`/`graph` only when the union is empty — matches `test_fingerprint_recompute_and_removal` and `test_recompute_fingerprint_scalar_safe`.
- **Receipt schemas** (`folio/link_authoring.py:35-233`): `relationship_id` serialization matches spec §8.1 byte-for-byte (`json.dumps([...], ensure_ascii=False, separators=(",", ":"))`); `authored_relationships` sorted by `relationship_id`; `removed_relationships` sorted by `(removed_at, relationship_id)` with a stable sort preserving append order on ties; removal cleanup is scoped by exact `(relation, target_id)` (verified by `test_remove_cleanup_scoped_by_relation_and_target`); removal-receipt id reuses a prior authored record's id or mints fresh with `removal_source` per §8.3.
- **Envelope/exit contract**: `folio/envelope.py` mutation envelope is `schema_version: "1.0"`, five fixed keys, commands `links.add`/`links.remove`/`analysis.init`/`deliverable.init`; `folio/graph_queries.py` graph envelope bumped independently to `"1.1"`; exit 0 (incl. no-op) / 1 (domain) / 2 (Click, via `_require_reason` callback) confirmed by `test_cli_*` suite; JSON-mode domain errors print the envelope once to stdout with empty stderr (`test_cli_domain_error_json_stdout_only`); no absolute paths appear in `result`/`error.message` in any inspected code path (all `resolve_within_root` `ValueError`s, which do carry absolute paths, are caught and replaced with sanitized `CaptureError` messages before reaching the operator).
- **Graph read-path additivity**: `operator_authored` is not present in `graph_queries.py`'s `_ORIGIN_EXCLUSION`/`_transit_reasons` exclusion logic, so authored edges are traversal-eligible by default per §9.3; the `authorship` edge object exposes only the four identity fields (`test_operator_authored_identity_strips_volatile`); node `source_fingerprint` computation is untouched (still keyed off `_confirmation_index`/`receipts`, not `_authorship_index`), matching §9.4's "no separate provenance fold-in" claim; `graph explain/path/affected` remain read-only under an authored edge (`test_graph_commands_readonly_with_operator_authored_edge`).
- **Frozen-corpus regression guard**: `test_frozen_gold_corpus_has_no_authorship_receipts` protects the "classification unchanged" claim for the released v1.7 gold corpus; historical `docs/specs/v1_7_0_folio_document_graph_operations_spec.md` is untouched in this diff.
- **Docs**: `CHANGELOG.md`/`README.md` changes accurately describe the shipped behavior (spot-checked against the code, no overclaims found); `docs/architecture/Folio_Ontology_Architecture.md` diff is a bounded, additive 48-line subsection as required.

## Disposition

APPROVE-WITH-FIXES — the implementation is correct and faithful to the frozen spec everywhere I could verify it (including three code paths I hand-verified because the test suite doesn't reach them). Nothing here is a functional defect; both findings are test-coverage gaps against explicitly named §14.1 acceptance scenarios (plus one spec-ambiguity NIT), and should be closed with the additional tests described above before this deliverable is treated as fully meeting its own frozen acceptance criteria.
