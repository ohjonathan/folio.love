---
id: folio-relation-capture-operations_phase_e_retro
deliverable_id: folio-relation-capture-operations
phase: E
role: retro
family: claude-opus
status: completed
---

# Phase E retro — folio-relation-capture-operations

## What shipped

Operator-authored dependency-relation capture: `folio links add` / `folio links
remove`, `folio deliverable init`, hardened `folio analysis init`, truthful
`operator_authored` provenance receipts, and a graph-JSON `schema_version`
1.0→1.1 extension adding the `operator_authored` origin class. Spec-first
lifecycle under provider-limited fallback.

## What went well

- **Spec-first caught real design bugs cheaply.** The B.1/B.2 design review
  found the two most important defects (init lacked a cross-client gate; scope
  classification was registry-indexed and bypassable) *before* any code existed,
  so they were fixed by amending the spec rather than rewriting code.
- **Reuse over reinvention.** Canonical-list logic stayed single-sourced in
  `folio/links.py`; the shared `managed_docs` core serves both init commands;
  the graph classifier extension mirrored the existing `_confirmation_index`
  pattern, so the 14 frozen scenarios and the three-origin fixture were
  untouched.
- **Adversarial review found a genuine crash** (D-1) that unit tests had missed:
  a malformed-but-present registry row crashing the fingerprint recompute. It is
  now guarded and regression-tested.

## What was hard / accepted limitations

- **Provider-limited fallback.** Cross-provider strict-P3 review was route-
  blocked; all review/verifier seats ran as isolated Claude-family subagent
  sessions. This is genuine independent review but not cross-provider diversity;
  `verify-lifecycle` honestly reports INCOMPLETE and maintainer review is the
  gate. Not papered over.
- **Two-file atomicity has a hard-kill limit.** A power loss between the document
  and registry writes can leave the registry `modified` cache stale (the
  authoritative canonical state in frontmatter is never lost). Documented rather
  than over-claimed.
- **Demand remains NOT EVALUATED.** The real corpus is a pre-curation capture
  vault with ~0 dependency edges; field validation is reported as workflow
  behavior only, not demand proof.

## Follow-ups (out of scope here)

- `folio/converter.py` writes frontmatter + registry outside the library lock —
  a pre-existing unlocked writer worth serializing on the same lock.
  **Resolved 2026-07-19** (deliverable
  `converter-diagram-retry-library-lock-hardening`): `_refresh_deck_diagram_flags`
  now acquires the shared library lock, re-reads deck + registry inside the lock,
  writes atomically with byte-exact rollback on registry-write failure, and
  reports lock contention as an operator-visible failure. See the relation-capture
  spec §7 "Lock discipline" resolution note and the `[Unreleased] → Fixed`
  changelog entry.
- Consider a curation verb to clear `review_status: flagged` on managed docs so
  the first `links add` from a freshly created doc doesn't require
  `--include-flagged`.
- If cross-provider review becomes runnable, re-adjudicate B.1/B.2/D.2/D.5 for
  strict P3.
