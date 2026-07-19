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
   raises `LibraryLockError` before any read/write (no mutation — proven
   byte-identical by `test_held_lock_blocks_...`); the CLI clause prints `✗ {e}`
   to stderr and exits 1 with no traceback, matching sibling lock-wrapped
   commands.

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

## Verdict

No blockers. The required behaviors are implemented and covered by deterministic
regression tests (no thread races). Provider-limited fallback: strict P3 not
certified — maintainer PR review remains the gate.
