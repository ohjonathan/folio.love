---
id: folio-relation-capture-operations_D.3_canonical_verdict
deliverable_id: folio-relation-capture-operations
phase: D.3
role: meta-consolidator
family: claude-opus
status: completed
consolidates: [D.1, D.2]
review_mode: provider-limited-fallback
strict_p3_certified: false
---

# D.3 canonical implementation verdict — folio-relation-capture-operations

Consolidates the D.1 (peer) and D.2 (peer, alignment, adversarial, product)
implementation-review seats. Review ran under the documented **provider-limited
fallback**: alignment (codex) and adversarial (gemini) seats were performed by
independent, isolated Claude-family sessions because the route profile forbids
cross-provider transmission of this private repository. Strict P3 is **not**
certified; maintainer PR review is the gate.

## D.2 seat dispositions

| Seat | Disposition |
|------|-------------|
| peer (claude-sonnet) | APPROVE-WITH-FIXES |
| alignment (assigned codex; ran claude-sonnet) | APPROVE-WITH-FIXES |
| adversarial (assigned gemini; ran claude-sonnet) | BLOCK |
| product (claude-sonnet-ux) | APPROVE-WITH-FIXES |

All seats ran the full credential-free suite (2612 passed, 5 skipped at review
time) and drove the real CLI / API. The adversarial BLOCK identified a genuine
crash path; it is closed in D.4 (see below).

## Blockers raised and their resolution (all CLOSED in D.4)

- **D-1 (BLOCKER, adversarial) — `recompute_graph_input_fingerprint` raised a
  raw `TypeError` (not `CaptureError`) on a present-but-malformed registry row**,
  crashing `links add/remove` and both init commands with a traceback and an
  empty `--json` envelope (violating spec §7 "cannot crash" and §10.2).
  *Fix (D.4):* the recompute now guards each `entry_from_dict` per target and
  skips a dangling or malformed row (treated as unresolvable), never raising.
  Covered by `test_link_authoring.test_recompute_tolerates_malformed_registry_row`
  and `test_capture.test_add_malformed_remaining_row_does_not_crash_json`.

## Concerns resolved in D.4

- **Orphan `.tmp` on a handled doc-write failure** (adversarial CONCERN):
  `enrich._atomic_write_text` (out of this deliverable's edit scope) leaves an
  orphan temp on failure. D.4 adds a scope-local atomic writer in `capture.py`
  and `managed_docs.py` that unlinks its temp on failure, restoring the
  byte-identical invariant. Covered by
  `test_capture.test_atomic_write_text_cleans_tmp_on_failure`.
- **Double-fault outcome untested** (peer/alignment CONCERN): D.4 adds
  `test_capture.test_double_fault_manual_recovery` asserting
  `error.recovery == "manual_required"` when both the registry write and the
  document restore fail.
- **`target_not_found` not re-checked under the lock** (adversarial CONCERN):
  `add` now re-checks target existence under the lock, matching spec §7.
- **Missing e2e coverage for §14.1 scenarios** (peer/alignment CONCERN): added
  `analysis init` cross-client refusal, init cross-engagement refusal + redirect,
  and the double-fault path tests.
- **`result.scope` semantics differ across commands** (alignment/product
  CONCERN): spec §10.1 now documents that link commands emit the per-edge scope
  enum while init commands emit the created document's `<client>/<engagement>`.
- **Flagged-message grammar** (product NIT): "source and target **are** flagged"
  when both endpoints are flagged.
- **Scope-gate precedence for a client-less non-reference target** (peer/alignment
  NIT): spec §6.1 now explicitly places the `target_unscoped` step before the
  cross-client comparison, matching the (safer) implementation.
- **Removal-receipt tie-break wording** (adversarial NIT): spec §8.3 corrected to
  state ties break by `relationship_id`, not append order.

## Preserved blockers

None — all D.1/D.2 blockers are closed by the D.4 fixes.

## Verification state at consolidation

Full credential-free suite after D.4: **2618 passed, 5 skipped**. Focused suite:
green. All 14 frozen Tier-4 GT scenarios and the existing three-origin-class
fixture remain unchanged.

## Disposition

**APPROVE** — proceed to D.5 verification and D.6. The implementation faithfully
realizes the amended spec, upholds the frozen graph contract and privacy/scope
invariants, and the one crash path found in review is closed and regression-
guarded. Provider-limited fallback is disclosed; strict P3 is not certified.
