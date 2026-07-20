---
id: converter-diagram-retry-library-lock-hardening_D2_claude-sonnet_adversarial
deliverable_id: converter-diagram-retry-library-lock-hardening
phase: D.2
role: adversarial
family: claude-sonnet
status: completed
evidence_mode: provider_limited_fallback
strict_p3_certified: false
---

# D.2 adversarial review (isolated Claude-family, provider-limited fallback)

**Scope reviewed:** the verified diff on `fix/converter-diagram-retry-library-lock`
— `folio/converter.py` (`_refresh_deck_diagram_flags`, `_atomic_write_deck`,
`_write_deck_and_registry`, lock import), `folio/cli.py` (`convert` handler
`LibraryLockError` clause), and `tests/test_diagram_retry.py`
(`TestRefreshDeckDiagramFlagsHardening`, 9 tests).

**Evidence mode.** Isolated Claude-family adversarial lens under the documented
provider-limited fallback (see `external_provider_blockage.md`). Not
cross-provider strict-P3 diversity; warning-only; maintainer review is the gate.

## Attacks attempted and outcomes

1. **Stale pre-lock snapshot.** Attempted to show the method computes its write
   from a read taken before lock acquisition. Refuted: all reads (deck content,
   `_read_existing_frontmatter`, `registry.load_registry`) are inside the
   `with library_lock(...)` block. Regression
   `test_frontmatter_reread_inside_lock_preserves_concurrent_update` injects an
   unrelated `relates_to` + `_llm_metadata` change at lock-acquire time and
   proves it survives — a pre-lock read would drop it.

2. **Body mutation.** Tried to find a path that rewrites the Markdown body.
   Refuted: only the leading frontmatter block is re-serialized via
   `_replace_leading_frontmatter`; `test_markdown_body_is_byte_identical`
   compares the exact post-fence segment.

3. **Rollback not byte-exact.** Checked whether rollback reconstructs bytes from
   decoded text (newline translation risk). Refuted: `_write_deck_and_registry`
   snapshots `read_bytes()` and restores via `write_bytes`;
   `test_registry_write_failure_rolls_back_document` asserts
   `read_bytes() == before` for both deck and registry.

4. **Orphan temp files.** Refuted: `_atomic_write_deck` unlinks its `.tmp` on
   `OSError`; the rollback path unlinks its `.rollback.tmp` on double-fault;
   `test_no_temp_files_after_success_and_handled_failure` covers both success
   and handled-failure exits. Note (non-blocking): the registry's own
   `registry.lock` (fcntl) persists by design and is correctly *not* asserted
   against.

5. **Lock leak / non-reentrancy deadlock.** Refuted: the context manager's
   `finally` unlinks `.folio.lock` on every path (including the early returns,
   which are inside the `with`); `test_lock_released_after_success_and_failure`
   re-acquires afterward. No callee in the retry chain re-acquires `.folio.lock`
   (`registry` uses a separate fcntl `registry.lock`), so the non-reentrant lock
   is never nested.

6. **Contention silently mutating or dumping a traceback.** Refuted: contention
   raises `LibraryLockError` before the sidecar/deck/registry write, leaving the
   sidecars, deck frontmatter, and registry unchanged (proven byte-identical by
   `test_held_lock_blocks_...`); the CLI clause prints `✗ {e}` to stderr and
   exits 1 with no traceback, matching sibling lock-wrapped commands. (Round 1
   overstated this as "no mutation" library-wide; the maintainer round below
   corrected both the lock placement and the wording — image extraction and the
   diagram cache run outside the lock and are not part of the guarantee.)

7. **Behavior drift for unregistered decks.** The prior code always rewrote the
   deck even when the id was missing/unregistered. Confirmed preserved via the
   `_atomic_write_deck`-only branch and
   `test_deck_only_write_when_id_not_registered`.

## Residual concerns (honest, non-blocking)

- **Eighth atomic-write copy.** This adds a local atomic-write helper alongside
  the repo's existing seven. Justified here (avoids cross-module private-import
  coupling and an unrelated refactor) but logged as follow-up debt to consolidate
  into a shared module.
- **Critical section is narrow by design.** Sidecar emit + extraction/render stay
  unlocked; a crash mid-retry can still leave sidecars refreshed while the
  frontmatter/registry refresh never ran. This matches the stated non-goal and
  the pre-existing two-file hard-kill limitation documented in the relation-
  capture retro; not introduced here.

## Verdict (round 1)

No blockers found by this isolated Claude-family lens. Provider-limited fallback:
strict P3 not certified — maintainer PR review remains the gate.

## Maintainer review round (2026-07-19) — P1/P2 findings, now resolved

The human maintainer's review of draft PR #98 caught **four real defects this
isolated Claude-family lens missed** — concrete evidence for why the
provider-limited fallback is warning-only and maintainer review is the gate. All
are now fixed with deterministic regression coverage:

1. **P1 — sidecars written before the lock.** In `convert_diagrams`, sidecar
   emission (`emit_diagram_notes`) ran *before* `_refresh_deck_diagram_flags`
   acquired the lock, so contention could occur after a sidecar mutation —
   contradicting "no mutation on contention." **Fix:** the lock is now acquired
   in `convert_diagrams` **before** sidecar emission and held across emission +
   refresh; the refresh was split into a lock-free core
   (`_refresh_deck_diagram_flags_locked`) + a self-locking wrapper to avoid
   nesting the non-reentrant lock. Regression:
   `test_held_lock_blocks_convert_diagrams_before_sidecar_emit`.
2. **P1 — body not byte-exact for CRLF.** `read_text`/`write_text` normalized
   CRLF→LF in the body. **Fix:** byte-level `_rewrite_frontmatter_preserving_body`
   preserves the body bytes exactly. Regression:
   `test_body_crlf_preserved_byte_for_byte`.
3. **P1 — fixed temp paths clobbered pre-existing files.** `deck.md.tmp` /
   `deck.md.rollback.tmp` could overwrite/remove an unrelated pre-existing file.
   **Fix:** operation-owned unique `tempfile.mkstemp` temps. Regression:
   `test_preexisting_temp_files_are_not_removed`.
4. **P2 — no CLI contention regression.** **Fix:**
   `test_lock_contention_reports_clean_error_no_traceback` proves exit 1, exactly
   one operator-facing error line, and no traceback even under `--verbose`.

Full credential-free suite after this corrective pass: **2654 passed, 5 skipped**
(+4 new regressions over the round-1 count). Strict P3 remains uncertified;
maintainer review is the gate. *(Superseded by round 2 below: final suite is
2656 passed, 5 skipped.)*

## Maintainer review round 2 (2026-07-19) — one regression + two doc inaccuracies

A second maintainer pass on the corrective commit found:

1. **P1 (runtime regression) — file mode dropped to `0600`.** `mkstemp` creates
   the temp at `0600`; `os.replace` then left a normally-`0644` deck at `0600`.
   **Fix:** `_atomic_write_deck` now `fchmod`s the temp to the original deck's
   permission bits before replace. Regressions:
   `test_atomic_write_preserves_file_mode_on_success` and
   `test_file_mode_preserved_across_rollback`.
2. **P2 — "leaves the library unmutated" too broad.** Image extraction and the
   diagram cache write *before* lock acquisition. Reworded to the accurate
   guarantee — **sidecars, deck frontmatter, and registry unchanged** — across
   code comments, changelog, spec, manifest, PR description, and validation
   artifacts.
3. **P2 — stale report counts.** The report's change-summary and comparison
   prose still said "9 new / +9" (final is 15 / +15) and predated the
   locked-core split; corrected.

Final full credential-free suite: **2656 passed, 5 skipped** (baseline 2641/5 →
+15). No further code behavior changed beyond the mode fix. Strict P3 remains
uncertified; maintainer review is the gate.
