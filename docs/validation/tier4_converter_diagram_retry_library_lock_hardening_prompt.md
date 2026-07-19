---
id: tier4_converter_diagram_retry_library_lock_hardening_prompt
deliverable_id: converter-diagram-retry-library-lock-hardening
tier: 4
role: validation-prompt
status: completed
---

# Prompt — converter diagram-retry library-lock hardening validation

## Task specification that drove this run

Close the concurrency/atomicity gap PR #97 recorded as out of scope:
`FolioConverter._refresh_deck_diagram_flags()` updated deck frontmatter and
`registry.json` without participating in the shared library lock and without
atomic rollback. Harden the short compound write so it:

- acquires the shared library lock immediately before reading and mutating
  canonical state, and releases it on success and every handled failure;
- re-reads the deck and registry inside the lock (no stale pre-lock snapshot);
- preserves concurrent/previously authored unrelated frontmatter (canonical
  relations, `_llm_metadata` receipts);
- changes only the intended diagram review flags/status and the corresponding
  registry review fields;
- preserves the Markdown body byte-for-byte;
- uses atomic writes and rollback (restore exact original document bytes if the
  registry write fails after the document write);
- removes operation-created temp files on success and handled failure and never
  removes a pre-existing file;
- treats lock contention as an explicit operator-visible failure with no
  mutation and no traceback, following existing CLI conventions;
- avoids nested acquisition of the non-reentrant library lock;
- keeps provider/extraction/render work outside the lock;
- preserves existing diagram-retry behavior when there is no contention/failure.

## Required regression coverage

Deterministic tests (no thread races) proving: held-lock blocks the refresh
(byte-identical); re-read-after-lock preserves an unrelated concurrent update;
successful refresh updates document + registry consistently; body byte-identical;
registry-write failure restores original document + registry; no temp files after
success and handled failure; lock released after success and failure; existing
diagram-retry tests remain green; the non-retry conversion path is unaffected.

## Constraints

No live provider calls; no corpus access; no package version bump; no tag,
release, or publication; sanitize all artifacts (no machine paths, usernames,
corpus identifiers, or secrets). Draft PR only; maintainer merges.

## Review mode

llm-dev lifecycle under the documented **provider-limited fallback** (external
Codex/Gemini seats route-blocked by `.llm-dev/routes.yaml`); strict P3 not
certified; maintainer PR review is the gate.
