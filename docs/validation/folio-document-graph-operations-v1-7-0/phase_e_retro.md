---
id: folio-document-graph-operations-v1-7-0-E-retro
deliverable_id: folio-document-graph-operations-v1-7-0
phase: E
role: retrospective
family: claude-opus
status: completed
provider_limited_fallback: true
canonical_p3_evidence: false
strict_p3_certified: false
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Phase E retrospective — folio-document-graph-operations-v1-7-0

## Outcome

Folio v1.7.0's read-only document-graph query slice (scope resolution,
in-memory projection, `explain`/`path`/`affected`, and the supersedes-cycle
doctor finding) is ready for maintainer review in a draft PR. Code validation
passes; strict P3 remains deliberately uncertified because external-provider
review diversity was unavailable.

## What worked

- Freezing determinism rules in spec v1.1 (§13) before Phase C prevented the
  implementation from inventing candidate ordering, path-count semantics, cycle
  normalization, and the whole-graph-invalid trigger. The four B.1 design
  findings were resolved in prose and re-reviewed clean at B.2.
- The **adversarial D.2 lens caught four real boundary bugs that the 14 gold
  scenarios did not exercise**: a digest node used as a query endpoint filtered
  as transit; scope classification reading a stale registry instead of
  authoritative frontmatter (a cross-client leak path); an `affected` aggregate
  that double-counted a node reached via two relation classes; and a corrupt
  registry row crashing with a raw `TypeError` instead of a structured envelope.
  All four were closed in D.4 with named regression tests.
- Reproducing each defect directly against the tree (not just against mocks)
  made the fixes verifiable: the D.5 verifiers re-ran the same regressions and
  confirmed closure.
- The provider-limited exception let the work proceed without disguising the
  route-policy limitation: every seat's frontmatter carries the actual
  `family: claude-opus`, the assigned family separately, and non-canonical flags.

## What didn't work

- **External-provider diversity was unavailable.** The read-only,
  cross-provider-forbidding route profile blocked the Codex (alignment) and
  Gemini (adversarial/verifier) seats, and `glm` is absent, so every review and
  verification lens was performed by same-family Claude sessions. This is
  genuine independent review but not strict-P3 cross-provider diversity, and it
  is disclosed as such.
- The D.1 local review did not find the four boundary defects that the D.2
  lenses later found; the local pass's limitation is preserved in
  `d1_local_review.md` rather than rewritten.
- The author/consolidator overlap (claude-opus authored Phase C and consolidated
  D.3) is a disclosed `self_review_caveats` limitation, warning-only.

## Quantitative record

- B.1 design findings resolved in spec v1.1 §13: 9 finding groups (2 blocking).
- D.2 implementation blockers found and closed in D.4: 4.
- D.2 should-fixes closed in D.4: 4.
- New regression tests: 4 named (`test_digest_endpoint_is_exempt_from_transit_filter`,
  `test_stale_registry_cross_client_is_redacted_by_frontmatter`,
  `test_affected_aggregation_excluded_not_double_counted`,
  `test_corrupt_registry_row_is_structured_error_not_crash`).
- Full credential-free suite after D.4: 2481 passed, 5 skipped.
- Focused graph tests: 94 passed.
- Persisted graph/cache/index/sidecar artifacts written: 0.
- Live provider credentials / content-bearing calls: 0.

## Follow-ups

1. Jonathan Oh reviews the draft PR; only a later approved merge may close #92.
2. After merge, run the separate v1.7.0 tag/GitHub/PyPI release checklist. This
   task intentionally does not perform it.
3. Re-run the route-blocked Codex/Gemini review/verifier seats (and a third
   verifier family) if the workspace/route policy changes; until then, never
   market this lifecycle as strict P3.
4. Tier-4 graph-traversal demand remains NOT EVALUATED and is retained as an
   accepted open risk (Issue #92); it is not closed here.

## Evidence-honesty statement

The implementation is approved for a draft PR, not autonomous release.
Provider-limited reviews are useful code evidence but not independent-family
proof. The expected non-zero lifecycle status, the actual-family disclosure on
every seat, the hash-bound blockage record, and the maintainer-review boundary
preserve that distinction. No prompt, repository file, credential, or corpus
content was transmitted to any external provider during this lifecycle.
