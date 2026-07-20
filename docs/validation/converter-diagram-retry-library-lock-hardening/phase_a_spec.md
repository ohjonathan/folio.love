---
id: converter-diagram-retry-library-lock-hardening_phase_a_spec
deliverable_id: converter-diagram-retry-library-lock-hardening
phase: A
role: spec-author
family: claude-opus
status: completed
---

# Phase A spec — converter diagram-retry library-lock hardening

## Problem

PR #97 gave every Folio lock-taking writer (`links add/remove`,
`analysis/deliverable init`, `enrich`, `refresh`, …) a shared discipline: they
serialize on `folio.lock.library_lock`, re-read canonical state inside the lock,
write atomically, and roll back on failure. One pre-existing writer was left out
and recorded as an out-of-scope limitation:
`FolioConverter._refresh_deck_diagram_flags()` updated a deck's markdown
frontmatter (`review_flags`, `review_status`) **and** the matching
`registry.json` review fields **without** taking the library lock and **without**
atomic rollback.

Consequences:

1. **Interleaving.** A concurrent Folio writer (e.g. `links add` authoring a
   `depends_on` edge, or an `_llm_metadata` receipt update) could commit between
   the converter's pre-lock frontmatter read and its write; the converter then
   wrote a stale snapshot, clobbering the concurrent change.
2. **Torn two-file write.** If the `registry.json` write failed after the deck
   write, the deck was left changed while the registry stayed stale — the two
   stores diverged with no rollback and an orphaned `.md.tmp` possible.

## Required behavior (normative)

- Acquire the shared library lock immediately before reading and mutating
  canonical state; keep provider/extraction/render/sidecar work outside it.
- Re-read the deck and registry **inside** the lock (never a pre-lock snapshot).
- Preserve concurrent/previously authored unrelated frontmatter, including
  canonical relations and `_llm_metadata` receipts.
- Change only the intended diagram-review flags/status and the corresponding
  registry review fields.
- Preserve the Markdown body byte-for-byte.
- Atomic writes + rollback: if the registry write fails after the document
  write, restore the exact original document bytes.
- Remove operation-created temp files on success and handled failure; never
  remove a pre-existing file.
- Release the lock on success and every handled failure.
- Treat lock contention as an explicit operator-visible failure — leaving the
  sidecars, deck frontmatter, and registry unchanged — with no traceback,
  following existing converter/CLI conventions (no new envelope). (Image
  extraction and the diagram cache run outside the lock and are not part of this
  guarantee.)
- Avoid nested acquisition of the non-reentrant library lock.
- Preserve existing diagram-retry behavior when there is no contention or write
  failure.

## Design

- `folio/converter.py`: import `library_lock` / `LibraryLockError`. In
  `convert_diagrams`, after extraction/render, acquire
  `with library_lock(library_root, "convert --diagrams")` **before** sidecar
  emission and hold it across both `emit_diagram_notes(...)` and the
  frontmatter/registry refresh — so lock contention (raised at acquisition,
  before any sidecar is written) leaves the sidecars, deck frontmatter, and
  registry unchanged. The extraction, render, and provider work stays outside
  the lock (image extraction and the diagram cache may already have been
  written; they are not part of the contention guarantee).
- Split the refresh into a **lock-free core**
  (`_refresh_deck_diagram_flags_locked`, called by `convert_diagrams` while it
  already holds the lock) and a **self-locking wrapper**
  (`_refresh_deck_diagram_flags`, for standalone callers) — so the non-reentrant
  lock is never acquired twice.
- The core does all reads (deck raw bytes, frontmatter, registry) under the
  caller's lock (no pre-lock snapshot) and rewrites via
  `_rewrite_frontmatter_preserving_body(raw, fm)`: a byte-level, CRLF-tolerant
  frontmatter replacement that preserves the Markdown **body bytes exactly**
  (including CRLF) and matches the original block's newline style.
- New module-local helpers mirror the relation-capture writer's correctness
  (`folio/capture.py`) rather than importing its private helper across modules
  (avoids an unstable cross-module dependency) or consolidating the repo's seven
  existing atomic-write copies (an unrelated refactor):
  - `_atomic_write_deck(path, data: bytes)` — writes raw bytes through an
    **operation-owned unique** `tempfile.mkstemp` temp (never a fixed
    `.md.tmp`), so a pre-existing temp file is never overwritten or removed;
    `fchmod`s the temp to the **original deck's permission bits** before replace
    (mkstemp creates `0600`, so this keeps e.g. `0644`); cleans up only its own
    temp on failure.
  - `_write_deck_and_registry(path, new_bytes, registry_path, data)` — snapshot
    the deck's **raw bytes**, atomic-write the deck, then save the registry; on
    registry-write `OSError` restore the exact bytes (also via a unique temp) and
    raise a plain `RuntimeError` (double-fault → "manual recovery required").
- `folio/cli.py` `convert` handler: an explicit `except LibraryLockError`
  clause before the generic `except Exception`, printing `✗ {e}` to stderr and
  exiting 1 with no traceback (even under `--verbose`) — matching the other
  lock-wrapped CLI commands.

## Non-goals (accepted)

- The lock covers the canonical-state mutations — sidecar emission plus the
  deck-frontmatter + registry write — but **not** the expensive
  extraction/render/provider work or the diagram cache (those stay outside the
  lock), nor the full non-retry `convert()` path (pre-existing).
- No new CLI surface, no package version bump, no graph-schema change.
- Consolidating the seven per-module `_atomic_write*` copies into a shared
  module is left as separate follow-up debt.

## Reviewability & review mode

Implementation-sequencing is `code-first-user-gated`: the verified diff and its
deterministic regression tests exist before the review fanout (the controlling
orchestration prompt gated the lifecycle on that diff). Review runs under the
**provider-limited fallback** contract — see `external_provider_blockage.md`.
Strict P3 is not certified; maintainer PR review is the gate.
