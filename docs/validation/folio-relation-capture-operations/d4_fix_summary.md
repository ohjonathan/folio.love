---
id: folio-relation-capture-operations_d4_fix_summary
deliverable_id: folio-relation-capture-operations
phase: D.4
role: fix-author
family: claude-opus
status: completed
---

# D.4 fix summary — folio-relation-capture-operations

Fixes applied on branch `agent/relation-capture-operations` in response to the
D.2 review, consolidated in D.3. All changes stay within manifest scope.

## Code

1. **`folio/link_authoring.py` — crash-hardening (closes D-1 BLOCKER).**
   `recompute_graph_input_fingerprint` now guards `entry_from_dict` per target
   inside a `try/except (TypeError, ValueError, KeyError)` and skips any
   dangling or malformed registry row, so it can never raise into the command
   layer. Preserves the "defensive recompute" guarantee (spec §7).

2. **`folio/capture.py` + `folio/managed_docs.py` — orphan-free atomic writes.**
   Added a scope-local `_atomic_write_text` (and hardened `_atomic_write_bytes`
   in capture) that unlink the temp file on any `OSError`, so a handled
   document-write failure leaves no orphan `<doc>.md.tmp` and the library stays
   byte-identical. (`enrich._atomic_write_text` is out of this deliverable's edit
   scope, so the cleanup lives in the two callers.)

3. **`folio/capture.py` — lock-scoped `target_not_found`.** `add` re-checks
   target existence under the library lock, closing the pre-lock TOCTOU window
   the spec §7 claims to close.

4. **`folio/capture.py` — flagged-message grammar.** "source and target **are**
   flagged" when both endpoints are flagged.

## Spec

5. **§6.1 / §7** — the `target_unscoped` step for a client-less non-reference
   target is now explicitly ordered before the cross-client comparison (matches
   the safer implementation).
6. **§8.3** — removal-receipt ordering tie-break corrected to `relationship_id`.
7. **§10.1** — documents that `result.scope` is the per-edge scope enum for link
   commands and the created document's `<client>/<engagement>` for init commands.
8. **§10.3** — adds the `document_exists` init-collision code to the taxonomy
   list (also added to `folio/envelope.ERROR_CODES`).

## Tests added

- `test_link_authoring.test_recompute_tolerates_malformed_registry_row`
- `test_capture.test_add_malformed_remaining_row_does_not_crash_json`
- `test_capture.test_atomic_write_text_cleans_tmp_on_failure`
- `test_capture.test_double_fault_manual_recovery`
- `test_managed_docs.test_analysis_init_refuses_cross_client_target`
- `test_managed_docs.test_init_refuses_cross_engagement_target_with_redirect`

## Result

Focused suite green; full credential-free suite: **2618 passed, 5 skipped**. All
14 frozen Tier-4 GT scenarios and the existing three-origin-class fixture remain
unchanged.
