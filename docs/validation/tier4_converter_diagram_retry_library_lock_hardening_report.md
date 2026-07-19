---
id: tier4_converter_diagram_retry_library_lock_hardening_report
deliverable_id: converter-diagram-retry-library-lock-hardening
tier: 4
role: validation-report
status: completed
---

# Validation report — converter diagram-retry library-lock hardening

## Gate decision

**PASS (implementation + regression + conformance)**, under the documented
**provider-limited fallback** review contract. Strict P3 is **not** certified;
the draft PR remains subject to maintainer review, which is the gate.

**Maintainer corrective pass (2026-07-19).** The maintainer's review of draft
PR #98 caught four real defects the isolated Claude-family review missed:
(P1) sidecars were emitted before the lock was acquired; (P1) body preservation
was not byte-exact for CRLF; (P1) fixed `.md.tmp`/`.md.rollback.tmp` paths could
remove pre-existing files; (P2) the CLI contention branch had no regression.
All are fixed and covered (see the invariant map). This is concrete evidence for
why provider-limited fallback is warning-only and maintainer review is the gate.

## Change summary

| File | Change |
|------|--------|
| `folio/converter.py` | Import `library_lock`/`LibraryLockError`; new local `_atomic_write_deck` + `_write_deck_and_registry` (raw-bytes snapshot, atomic tmp-then-replace, byte-exact rollback on registry-write `OSError`, temp cleanup); `_refresh_deck_diagram_flags` now wraps its entire read+mutate+write in `library_lock`, reading deck/frontmatter/registry inside the lock. |
| `folio/cli.py` | Explicit `except LibraryLockError` clause in the `convert` handler (before generic `except Exception`): `✗ {e}` to stderr, exit 1, no traceback. |
| `tests/test_diagram_retry.py` | `TestRefreshDeckDiagramFlagsHardening` (9 deterministic tests) + imports. |
| Docs | CHANGELOG `[Unreleased] → Fixed`; relation-capture spec §7 dated resolution note (history preserved); relation-capture `phase_e_retro` follow-up marked resolved; relation-capture tracker row; this deliverable's manifest, tracker, spec, blockage evidence, D.2 adversarial review, retro, and validation quartet. |

## Metrics

| Check | Result |
|-------|--------|
| Diagram-retry file (`tests/test_diagram_retry.py`) | 37 passed (24 pre-existing + 13 new hardening) |
| Focused converter/lock/registry/capture/managed-doc set | 328 passed |
| Frozen Tier-4 graph scenarios (`test_graph_queries*`, `test_graph_cli`) | 99 passed |
| Tier-4 standalone oracle scripts (committed sanitized fixtures) | both exit 0 |
| **Full credential-free suite** | **2654 passed, 5 skipped** |
| Baseline (`main`, before change) | 2641 passed, 5 skipped |
| Delta | +13 (all new/updated hardening tests) |
| `git diff --check` | clean |
| Markdown links in changed docs | no inline links introduced; backtick path references verified to resolve |
| `scripts/llm-dev verify <manifest>` | PASS (4/4: schema, p3, gate-categories, artifact-paths) |
| `scripts/llm-dev verify-lifecycle <manifest> --mode provider-limited-fallback` | `status=review_pending` (no forged receipt inventory; strict P3 not certified — truthful) |
| `scripts/llm-dev doctor` | PASS |
| `ontos doctor` | 6 passed, 0 failed, 6 warnings (pre-existing/environmental; no hard errors) |

## Invariant → proof map

| Required invariant | Regression test |
|--------------------|-----------------|
| Held lock blocks refresh; deck + registry byte-identical | `test_held_lock_blocks_refresh_and_leaves_state_byte_identical` |
| Frontmatter re-read inside the lock (unrelated concurrent update preserved) | `test_frontmatter_reread_inside_lock_preserves_concurrent_update` |
| Success updates document + registry consistently | `test_success_updates_document_and_registry_consistently` |
| Markdown body byte-identical | `test_markdown_body_is_byte_identical` |
| Registry-write failure restores original document + registry | `test_registry_write_failure_rolls_back_document` |
| No temp files after success and handled failure | `test_no_temp_files_after_success_and_handled_failure` |
| Lock released after success and failure | `test_lock_released_after_success_and_failure` |
| Prior deck-only behavior for unregistered id preserved | `test_deck_only_write_when_id_not_registered` |
| Non-retry `convert()` path unaffected | `test_non_retry_convert_path_does_not_use_the_locked_refresh` (+ full suite exercises real `convert()`) |
| **(P1) Lock held before sidecar emission → no mutation on contention** | `test_held_lock_blocks_convert_diagrams_before_sidecar_emit` |
| **(P1) Body byte-exact incl. CRLF** | `test_body_crlf_preserved_byte_for_byte` |
| **(P1) Pre-existing temp files never removed** | `test_preexisting_temp_files_are_not_removed` |
| **(P2) CLI contention: exit 1, one error line, no traceback (verbose)** | `test_lock_contention_reports_clean_error_no_traceback` |

## Comparison to baseline

No test regressed; the only count change is +9 new tests. PR #97's frozen Tier-4
graph contract is unaffected (99 graph scenarios + both oracle scripts green).

## Redaction

No machine paths, usernames, corpus identifiers, document titles/excerpts,
credentials, or secrets appear in any committed artifact. Commands in the session
log are repo-relative. The `Ontos_Context_Map.md` regeneration side-effect from
activation was reverted to keep this PR scoped.

## Provider-limited fallback (honest status)

External Codex/Gemini strict-P3 review/verifier seats are route-blocked by
`.llm-dev/routes.yaml` (read-only workspace; cross-provider transmission
forbidden). Review ran as an isolated Claude-family adversarial lens
(`review-board/…-D.2-claude-sonnet-adversarial.md`). `verify-lifecycle` reports
`review_pending`. No receipts were fabricated. Maintainer PR review is the gate.
