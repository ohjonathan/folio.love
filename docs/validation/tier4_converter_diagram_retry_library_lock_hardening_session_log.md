---
id: tier4_converter_diagram_retry_library_lock_hardening_session_log
deliverable_id: converter-diagram-retry-library-lock-hardening
tier: 4
role: session-log
status: completed
---

# Session log — converter diagram-retry library-lock hardening

Chronological record. Commands are repo-relative (run from the repository root);
absolute machine paths are intentionally omitted for redaction.

## 1. Activation & preflight

- `git status --porcelain` → empty (clean tree, branch `main`).
- `git fetch origin` → exit 0.
- `git merge-base --is-ancestor 9f4a7bee8216b3b824cfb3957d27fa882727e217 origin/main`
  → exit 0 (PR #97 merge commit is an ancestor of `origin/main`;
  `origin/main` tip is that merge commit).
- `ontos activate` → `usable_with_warnings` (615 docs; 0 validation errors,
  541 warnings; recommended action: continue with direct reads). Loaded Tier-1
  set: folio_ontology_architecture, product requirements, implementation
  roadmap, graphify lessons, prioritization matrix.
- `scripts/llm-dev doctor` → PASS (framework v2.0.0; git/bash/python3/
  check-jsonschema present; worker CLIs claude/codex/gemini present).
- `git switch -c fix/converter-diagram-retry-library-lock origin/main` → exit 0.
  `ontos activate` had regenerated `Ontos_Context_Map.md` (timestamp + doc
  count 585→615, reflecting other work); restored to baseline with
  `git restore Ontos_Context_Map.md` to keep this PR scoped. Tree clean again.

## 2. Implementation

- `folio/converter.py`: added `from .lock import library_lock, LibraryLockError`;
  added module-local `_atomic_write_deck` and `_write_deck_and_registry`
  (raw-bytes snapshot, atomic tmp-then-replace, registry save, byte-exact
  rollback on registry-write `OSError`, temp cleanup on every handled failure);
  rewrote `_refresh_deck_diagram_flags` to wrap the entire read+mutate+write in
  `with library_lock(library_root, "convert --diagrams")`, reading deck content,
  frontmatter, and registry inside the lock.
- `folio/cli.py`: added a local `from .lock import LibraryLockError` and an
  explicit `except LibraryLockError` clause (before the generic `except
  Exception`) in the `convert` handler — prints `✗ {e}` to stderr, exits 1, no
  traceback.
- Import sanity: `./.venv/bin/python -c "import folio.converter, folio.cli"`
  → exit 0; helpers present; lock imported in converter.

## 3. Regression tests

- Added `TestRefreshDeckDiagramFlagsHardening` (9 tests) plus imports to
  `tests/test_diagram_retry.py`. Mechanisms: held-lock context manager;
  monkeypatched `library_lock` injecting an unrelated frontmatter change on
  entry; injected `OSError` on `registry.save_registry`; byte-snapshot
  comparisons; `.folio.lock` presence checks; `inspect.getsource` guard for the
  non-retry path.
- `./.venv/bin/python -m pytest tests/test_diagram_retry.py -q` → 33 passed
  (24 pre-existing + 9 new).

## 4. Documentation

- `CHANGELOG.md` `[Unreleased] → Fixed`: added the converter hardening entry.
- `docs/specs/folio_relation_capture_operations_spec.md` §7 "Lock discipline":
  appended a dated (2026-07-19) resolution note; preserved the historical
  limitation sentence.
- `docs/validation/folio-relation-capture-operations/phase_e_retro.md`: marked
  the converter follow-up **Resolved 2026-07-19** (original text preserved).
- `docs/trackers/folio-relation-capture-operations.md`: added a resolution row.
- llm-dev deliverable: `scripts/llm-dev new converter-diagram-retry-library-lock-hardening`
  scaffolded the manifest + tracker; the manifest was tailored to this
  deliverable (scope, cardinality, gates, provider-limited fallback blocks);
  authored spec, external-provider blockage evidence, an isolated Claude-family
  D.2 adversarial review, retro, and this validation quartet.

## 5. Verification

- `./.venv/bin/python -m pytest tests/test_diagram_retry.py tests/test_diagram_notes.py tests/test_diagram_extraction.py tests/test_registry.py tests/test_capture.py tests/test_managed_docs.py tests/test_converter_integration.py -q`
  → 324 passed.
- `./.venv/bin/python -m pytest tests/ -q` → 2650 passed, 5 skipped
  (baseline 2641/5 → +9 new tests; no regression).
- Frozen Tier-4 graph scenarios and lock/rollback/atomic subsets: green (part of
  the full run and the focused run).
- `git diff --check`, Markdown link checks, `scripts/llm-dev verify <manifest>`,
  `scripts/llm-dev verify-lifecycle <manifest> --mode provider-limited-fallback`,
  `scripts/llm-dev doctor`, and `ontos doctor` results are recorded in the
  report.

## 6. Maintainer corrective pass (round 2)

The maintainer reviewed draft PR #98 and requested four corrections before merge:

- **P1** — lock acquired after sidecar emission. Moved `library_lock` into
  `convert_diagrams` to wrap `emit_diagram_notes` + the refresh (acquired before
  emission); split the refresh into `_refresh_deck_diagram_flags_locked` (lock-free
  core) + `_refresh_deck_diagram_flags` (self-locking wrapper) to avoid nesting
  the non-reentrant lock. Extraction/render stay outside the lock.
- **P1** — body not byte-exact for CRLF. Added byte-level, CRLF-tolerant
  `_rewrite_frontmatter_preserving_body`; helpers now write raw bytes.
- **P1** — fixed `.md.tmp`/`.md.rollback.tmp` could remove pre-existing files.
  `_atomic_write_deck` now uses `tempfile.mkstemp` operation-owned unique temps;
  rollback reuses it.
- **P2** — no CLI contention regression. Added a CliRunner test (plain + `-v`).

New regressions added: `test_held_lock_blocks_convert_diagrams_before_sidecar_emit`,
`test_body_crlf_preserved_byte_for_byte`, `test_preexisting_temp_files_are_not_removed`,
`test_lock_contention_reports_clean_error_no_traceback`.

A second maintainer round then caught one runtime regression and two doc
inaccuracies introduced by these fixes: (P1) `mkstemp` left the deck at `0600`
instead of its original mode — fixed by `fchmod`-ing the temp to the original
deck's permission bits before replace, with regressions
`test_atomic_write_preserves_file_mode_on_success` and
`test_file_mode_preserved_across_rollback`; (P2) reworded the over-broad
"leaves the library unmutated" to "sidecars, deck frontmatter, and registry
unchanged" across code/changelog/spec/manifest/PR/validation artifacts; (P2)
corrected stale `9`/`+9` counts and the pre-split implementation summary in the
report.

Re-verification: `tests/test_diagram_retry.py` 39 passed; focused set 328 passed;
full credential-free suite **2656 passed, 5 skipped**; frozen Tier-4 99 passed;
`git diff --check` clean; `scripts/llm-dev verify` PASS; changed-path scope OK
(17 paths); `verify-lifecycle --mode provider-limited-fallback` → review_pending;
`ontos doctor` OK. PR #98 stays **draft** for another maintainer review.

No live provider calls were made and no corpus was accessed at any point.
