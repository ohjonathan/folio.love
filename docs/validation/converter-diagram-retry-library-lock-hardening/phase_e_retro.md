---
id: converter-diagram-retry-library-lock-hardening_phase_e_retro
deliverable_id: converter-diagram-retry-library-lock-hardening
phase: E
role: retro
family: claude-opus
status: completed
---

# Phase E retro — converter diagram-retry library-lock hardening

## What shipped

The diagram-retry refresh now serializes per-slide sidecar emission plus the
deck-frontmatter + `registry.json` review-field write on the shared library lock
(acquired in `convert_diagrams` before sidecar emission), re-reads the deck and
registry inside the lock, writes atomically through operation-owned unique temp
files that preserve the deck's file mode, and rolls the deck back to its exact
prior bytes if the registry write fails. Lock contention surfaces as an
operator-visible `folio convert` failure — leaving the sidecars, deck
frontmatter, and registry unchanged — with no traceback. The Markdown body is
preserved byte-for-byte (including CRLF); extraction/render/provider work stays
outside the lock (image extraction and the diagram cache may already have been
written and are not part of the contention guarantee). Closes the Phase-E
follow-up recorded by
`folio-relation-capture-operations` and the limitation noted in that deliverable's
spec (§7 "Lock discipline").

## What went well

- **Reuse over reinvention.** The fix mirrors the already-hardened relation-
  capture writer's correctness (byte-snapshot rollback, atomic tmp-then-replace,
  lock-then-re-read) instead of inventing a new pattern. Existing `library_lock`,
  `registry.save_registry`, and `_replace_leading_frontmatter` were reused as-is.
- **Deterministic proofs.** All 15 regressions use held-lock context managers, a
  monkeypatched lock that injects a concurrent write on entry, injected `OSError`,
  byte/mode assertions, and a CliRunner contention check — no thread-timing races.
  Each maps to a required invariant.
- **Scope stayed tight.** Two source files touched; the non-retry `convert()`
  path and the expensive conversion work were left unlocked by design. The
  package version and graph schema were untouched.

## What was hard / accepted limitations

- **Provider-limited fallback.** External Codex/Gemini strict-P3 seats are
  route-blocked by `.llm-dev/routes.yaml`; review ran as isolated Claude-family
  sessions. `verify-lifecycle` honestly reports INCOMPLETE and maintainer review
  is the gate. Not papered over. See `external_provider_blockage.md`.
- **Narrow critical section.** The lock now serializes sidecar emission together
  with the frontmatter + registry write, but extraction/render and the diagram
  cache stay outside it by design; a crash before the lock is acquired can leave
  the cache/images ahead of the sidecars and frontmatter. This is the intended
  minimal scope and matches the pre-existing two-file hard-kill limitation; not a
  new gap.
- **Eighth atomic-write copy.** Introduced a local atomic-write helper rather than
  couple to a private cross-module helper or refactor all seven copies. Logged
  below as follow-up.

## Maintainer corrective pass (2026-07-19)

The human maintainer's review of draft PR #98 caught four real defects the
isolated Claude-family review missed, all now fixed with regression coverage:
(P1) the lock was acquired *after* sidecar emission — moved to before emission,
held across emission + refresh, with the refresh split into a lock-free core to
avoid nesting the non-reentrant lock; (P1) body was not byte-exact for CRLF —
now rewritten at the byte level; (P1) fixed `.md.tmp`/`.md.rollback.tmp` paths
could clobber pre-existing files — now operation-owned unique `mkstemp` temps;
(P2) no CLI contention regression — added. A second maintainer round then caught
one regression the round-1 fix introduced — `mkstemp` left the deck at `0600`
instead of its original mode (fixed with `fchmod` + two mode regressions) — plus
two doc inaccuracies (the over-broad "leaves the library unmutated" wording, now
"sidecars, deck frontmatter, and registry unchanged"; and stale `9`/`+9` counts
in the report). This is direct evidence for why the provider-limited fallback is
warning-only and maintainer review is the gate.

## Verification

- Full credential-free suite: **2656 passed, 5 skipped** (baseline 2641/5 → +15
  new/updated hardening tests, incl. the maintainer-corrective regressions from
  both review rounds — sidecar/lock, CRLF, temp-file survival, CLI contention,
  and file-mode preservation).
  Frozen Tier-4 graph scenarios green (no PR #97 regression). `git diff --check`
  clean. Manifest conformance (`scripts/llm-dev verify`) passes;
  `verify-lifecycle --mode provider-limited-fallback` reports the truthful
  incomplete state.

## Follow-ups (out of scope here)

- Consolidate the repo's per-module `_atomic_write*` copies (now eight, incl. the
  two added here) into a single shared helper module.
- If cross-provider review becomes runnable, re-adjudicate B.1/D.2/D.5 for
  strict P3.
