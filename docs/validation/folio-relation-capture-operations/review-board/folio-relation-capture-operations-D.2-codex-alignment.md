---
id: folio-relation-capture-operations-D.2-codex-alignment
deliverable_id: folio-relation-capture-operations
phase: D.2
role: alignment
family: claude-sonnet
assigned_family: codex
actual_family: claude-sonnet
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Codex/OpenAI) blocked by route profile; ran claude-sonnet"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection, direct-run]
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session; external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Alignment review — folio-relation-capture-operations / D.2 / alignment (assigned codex)

## Method

Read the frozen spec (`docs/specs/folio_relation_capture_operations_spec.md`),
the full diff (`git diff origin/main --stat`: 37 files, +5286/-153), and the
manifest (`frameworks/manifests/folio-relation-capture-operations.yaml`).
Confirmed `git diff origin/main -- pyproject.toml` and
`git diff origin/main -- docs/specs/v1.7.0_folio_document_graph_operations_spec.md`
are both empty. Ran the full credential-free suite
(`.venv/bin/python -m pytest tests/ -q`: **2612 passed, 5 skipped**), the
manifest's own conformance and scope-path gates
(`scripts/llm-dev verify frameworks/manifests/folio-relation-capture-operations.yaml`
→ PASSED; `verify-changed-path-scope.sh` → OK, 37/37 changed paths in scope;
the cardinality-command-surface check → OK), and the
`G-scope-no-graph-artifact` gate command directly (no `graph.json` /
`graph-cache.json` / `.folio-graph` / `docs/graph.graphml` present). Built a
disposable scratch library
(`/private/tmp/.../scratchpad/demo_lib`, outside the repo) and drove
`folio links add/remove`, `folio analysis init`, and `folio deliverable init`
directly through `.venv/bin/python -m folio -c <scratch>/folio.yaml ...` to
observe real envelope output rather than relying on test assertions alone.
Also independently reproduced (via a monkeypatch script, not committed) the
`write_failed`/`manual_required` double-fault branch in `folio/capture.py` to
confirm its correctness where no test reaches it. Cross-checked the
just-completed `folio-relation-capture-operations-D.2-claude-sonnet-peer.md`
peer artifact and independently re-verified its two CONCERN findings from the
code and a live run rather than taking them on faith.

## Contract and non-goal checks (all pass)

- **No automatic inference of `depends_on`/`draws_from`.** Both fields are
  written only by explicit operator invocation of `links add`,
  `analysis init`, or `deliverable init` (`folio/capture.py`,
  `folio/managed_docs.py`); `folio/enrich.py` is untouched by this diff and
  continues to propose only `supersedes`/`impacts`.
- **No version bump.** `git diff origin/main -- pyproject.toml` is empty.
- **No cache/sidecar/graph DB.** Graph commands remain read-only
  (`test_graph_commands_readonly_with_operator_authored_edge`); confirmed no
  persisted graph artifact exists after exercising every command by hand.
- **Historical v1.7.0 spec unmodified.** `git diff origin/main -- docs/specs/v1.7.0_folio_document_graph_operations_spec.md` is empty.
- **All 14 stable error codes from spec §10.3 are present verbatim** in
  `folio/envelope.py`'s `ERROR_CODES` tuple: `registry_corrupt`,
  `source_not_found`, `target_not_found`, `source_type_invalid`, `self_link`,
  `cross_client_forbidden`, `cross_engagement_requires_opt_in`,
  `flagged_input_requires_opt_in`, `target_unscoped`, `frontmatter_corrupt`,
  `path_escape`, `lock_unavailable`, `write_failed`, `document_exists` — no
  extra codes, none missing. (The review brief for this seat cites 13; the
  spec's own §10.3 text enumerates 14 by my count, and the implementation
  matches the spec's enumeration exactly, so this is not treated as a
  discrepancy.)
- **CLI grammar matches spec §3.1–§3.3** — verified against live `--help`
  output for `links add`, `links remove`, `analysis init`, `deliverable init`:
  argument order, option names (`--relation`, `--reason`,
  `--cross-engagement`, `--include-flagged`, `--json`, `--authority`,
  `--draws-from`/`--depends-on` repeatable), and defaults all match.
- **Two-envelope schema distinction holds.** `folio/envelope.py`
  (`SCHEMA_VERSION = "1.0"`, mutation/init envelope) and
  `folio/graph_queries.py` (`SCHEMA_VERSION = "1.1"`, graph-query envelope) are
  independent; a live `graph explain --json` run shows `schema_version: "1.1"`
  with the new `authorship` block, while `links add --json` shows
  `schema_version: "1.0"`.
- **Docs corrections are accurate.** `README.md`/`CHANGELOG.md` correctly
  state `folio enrich` proposes only `supersedes`/`impacts`, that
  `depends_on`/`draws_from` are operator-authored via `links add`/`remove`
  (never auto-inferred), and that `folio digest` still auto-writes its
  aggregation `draws_from` edges — spot-checked against the code, no
  overclaims found.
- **Manifest scope respected.** Every changed path is inside
  `scope.allowed_paths`/`allowed_path_patterns` (`verify-changed-path-scope.sh`
  confirms 37/37); no forbidden path (`pyproject.toml`, `.env`,
  `.llm-dev/framework/`, `dist/`) is touched.

## Findings

**[CONCERN] Three named §14.1 acceptance scenarios have no end-to-end test, independently reproduced from the code rather than taken from the peer artifact.** Spec §14.1 explicitly requires: (a) init refuses a cross-client target for **both** `analysis init` and `deliverable init`; (b) init refuses a same-client cross-engagement target and directs to `links add --cross-engagement`; (c) the `write_failed` double-fault path surfaces the distinct "manual recovery required" message. I confirmed by grep that `tests/test_analysis_docs.py` contains no `cross_client`/`cross_engagement` assertion at all (only `tests/test_deliverable_docs.py::test_deliverable_refuses_cross_client_target` covers (a), and only for `deliverable init`); no test in either file exercises (b) for either command; and `grep -rn "manual_required" tests/` shows only `tests/test_envelope.py`'s synthetic `CaptureError` construction, never a real double-OSError run through `folio/capture.py`'s or `folio/managed_docs.py`'s actual write path. I independently drove all three gaps against a live scratch library / a monkeypatch script (not against test code) and confirmed the implementation itself is correct in every case: `deliverable init memo --draws-from OtherCo_e1_analysis_x` → `cross_client_forbidden` with no `OtherCo` in the message; `deliverable init memo --draws-from AcmeCo_e2_analysis_other` → `cross_engagement_requires_opt_in` directing to `folio links add --cross-engagement`; and a monkeypatched double-`OSError` (`registry_mod.save_registry` + `capture._atomic_write_bytes` both raising) correctly yields `CaptureError(code="write_failed", extra={"recovery": "manual_required"})` with the "MANUAL RECOVERY REQUIRED" message. This is a regression-safety-net gap against the deliverable's own frozen acceptance criteria, not a behavior defect — but it means a future refactor could silently break any of these three paths without any test failing.

**[CONCERN] `result.scope` for `analysis.init`/`deliverable.init` does not use the frozen four-value enum spec §10.1 requires.** §10.1 ("Envelope (mutation & init commands)") states the envelope's `result` must include "a scope disclosure (`result.scope`, one of the string values `in_engagement`, `cross_engagement`, `same_client_context`, `global_reference`)," with no textual carve-out for init commands. Verified live: `folio links add ... --json` correctly emits `"scope": "in_engagement"` (or `null` for a no-op) from one of the frozen enum values (`folio/capture.py`'s `_classify_add_scope` return values feed directly into it). But `folio analysis init ... --json` emits `"scope": "AcmeCo/e1"` — the new document's own `client/engagement` label from `ManagedDocResult.to_result_payload()` (`folio/managed_docs.py:72`) — never one of the four enum strings. This is a plausible interpretation gap rather than a clear-cut violation: init can classify multiple independent targets (`--draws-from`/`--depends-on`, each individually scope-gated by `_classify_init_target`), so no single enum value can represent "the" scope disclosure the way it can for a single-target `links add`. But as literally written, §10.1 applies the same sentence to both command families, and the shipped `result.scope` shape for init diverges from it without the spec or the code documenting the divergence. Recommend either amending §10.1 to state the init-specific `client/engagement` label explicitly (and drop the "one of" enum framing for init), or per-target scope reporting parallel to `relations`.

**[NIT] `target_not_found` messages for `analysis init`/`deliverable init` omit the "exact registered ids only; no title matching" clause spec §10.3 requires generally.** §10.3: "`source_not_found` / `target_not_found` messages state that these commands accept exact registered ids only (no title matching)..." — no command-family qualifier. `links add`/`links remove`'s `source_not_found`/`target_not_found` messages correctly include this clause (`folio/capture.py:71-75`, `:304-308`). But the init commands' unknown-target path (`folio/managed_docs.py`'s `ValueError("Unknown input document(s): ...")`, wrapped into `CaptureError("target_not_found", ...)` at the CLI layer in `folio/cli.py`) does not — verified live: `deliverable init memo --draws-from does_not_exist_id --json` → `"message": "Unknown input document(s): does_not_exist_id"`, with no exact-id clarification. Low severity: the docstring in `folio/analysis_docs.py:create_analysis_document` explicitly documents this as the "legacy tuple-returning API" contract being preserved, so the omission is a deliberate backward-compatibility choice, not an oversight — but it means the exact-ID-only rule is explained inconsistently across two closely related command families that both hit the identical error code.

**[NIT] Scope-gate precedence for a fully client-less, non-`reference` target deviates from a literal reading of spec §6.1 rule 9's bullet order — confirmed independently in the code, not just asserted by the peer artifact.** Rule 9 orders: (1) global-reference allowed, (2) `target.client != source.client` → `cross_client_forbidden`, (3) same-client-no-engagement → context-allowed or `target_unscoped`. Read literally, a target with `client` entirely absent satisfies `target.client != source.client` (`None != "ClientA"`) and would hit bullet 2 first. Both `folio/capture.py:164-170` (`_classify_add_scope`, comment "# 2. Unscoped, non-reference target with no client") and `folio/managed_docs.py:120-127` (`_classify_init_target`) instead special-case "no client at all" to `target_unscoped` *ahead of* the cross-client comparison. This is arguably the more defensible behavior (an unknown-client target cannot truthfully be called "cross-client"), it is applied identically in both write paths, and it discloses nothing about the target either way — but it is a real deviation from the frozen bullet order as written, and no test pins the client-less case specifically (`tests/test_capture.py::test_add_unscoped_target` only covers a target that has a client). Recommend amending §6.1 to state the "absent client" precedence explicitly rather than leaving the literal bullet order silently overridden by both implementations in the same direction.

**[NIT] The deliverable's own tracker is stale relative to the code in this diff.** `docs/trackers/folio-relation-capture-operations.md` still marks phase B as `pending`, C as `pending`, and D.1–D.6 as `pending`, even though `docs/validation/.../folio-relation-capture-operations_B.3_canonical_verdict.md` (APPROVE) and a fully implemented, fully-passing Phase C already exist in the tree, and a D.2 peer artifact was completed before this one. This is a bookkeeping gap, not a contract violation — the gate prerequisites I ran (`G-scope-paths`, `G-cardinality-command-surface`, manifest conformance) all pass regardless of tracker freshness — but the tracker is a named governance artifact and should be updated before D.3 consolidation for anyone using it as a status source of truth.

## Disposition

APPROVE-WITH-FIXES
