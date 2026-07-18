---
id: folio-latest-model-policy-v1-6-0-E-retro
deliverable_id: folio-latest-model-policy-v1-6-0
phase: E
role: retrospective
family: codex
status: completed
provider_limited_fallback: true
canonical_p3_evidence: false
---

# Phase E retrospective

## Outcome

Folio v1.6.0's issue-82 implementation is ready for maintainer review in a
draft PR. The release surface now has one coherent readiness design across
model policy, config cohorts, provider lookup, doctor, setup, conversion,
ingest, enterprise gateways, and base-install PPTX extraction. Code validation
passes; strict P3 remains deliberately uncertified.

## What worked

- Expanding the manifest before Phase A prevented model policy, setup, and
  runtime preflight from acquiring contradictory credential or routing rules.
- The immutable prepared route made the one-probe and zero-post-skip-call
  promises mechanically testable across analysis, diagrams, depth, entities,
  and interaction processing.
- Review using production SDK shapes was materially better than relying on
  string/list mocks. It caught both the Google finish-reason enum mismatch and
  hidden Pager pagination despite an otherwise green suite.
- Running the full suite on Python 3.10 and 3.13 locally exposed the test-only
  `tomllib` mistake before CI.
- The plain-wheel script proved the actual user install path by generating a
  PPTX outside the repository after installing only the built wheel.
- The provider-limited exception let work proceed without disguising the
  tenant-policy limitation; actual-family fields and noncanonical flags remain
  visible in every substitute artifact.

## What did not work initially

- The first implementation tests treated a bounded model-list prefix as a full
  catalog and modeled Google's production enum/Pager as ordinary Python values.
- Local review missed several cross-component edges that independent lenses
  later found: dynamic-fallback cache policy, ingest audit identity, setup
  migration, and irrelevant dependency probes.
- Initial renderer fixtures wrote to the real home staging directory, which is
  inappropriate inside a managed workspace.
- Build validation required two distinct recoveries: install the local build
  tool, then permit isolated dependency resolution when sandbox DNS blocked it.
- The desktop platform could not export the raw conversation, so the required
  chat-log artifact uses the documented decision-summary exception.
- The provider-limited internal board missed a simple mixed-input interaction:
  one invalid batch glob entry could abort healthy files. External PR
  falsification materially improved the result even after every internal gate
  was green.
- Lifecycle policy needs two independent axes: semantic pinning/dynamic-alias
  behavior and provider deprecation/retirement state. Treating “stable ID
  shape” as “active lifecycle” allowed a retired model to rank first.
- The first external-review response over-anchored on the literal deprecation
  table and missed the release-policy question. Correct synthesis preserves the
  direct Sonnet 4-to-4.6 hop while chaining it to the current Sonnet 5 target,
  then verifies that request parameters and SDK support make that target usable.
- Env-file safety requires one record-boundary definition shared by parser,
  validators, and updater. Rejecting only CR/LF let invisible Unicode
  separators truncate secrets and graft stale tails despite atomic 0600 writes.

## Quantitative record

- v1.5.2 baseline: 2188 passed, 6 skipped.
- v1.6.0 final: 2358 passed, 5 skipped on Python 3.10, 3.13, and 3.14.
- Net passing regression increase: 170.
- Clean-wheel real-PPTX extraction: PASS.
- D.2 findings corrected: 7 canonical finding groups.
- Live provider credentials/content requests: 0.

Post-PR-falsification local result: 2373 passed, 5 skipped on all three Python
versions, plus a clean-wheel real-PPTX PASS.

The consolidated-review rerun supersedes that earlier quantitative endpoint;
its local endpoint is 2438 passed, 5 skipped on Python 3.10, 3.13, and the
local interpreter, plus clean-wheel PPTX/Anthropic PASS and aggregate 22/22.
The final pushed-commit CI result is recorded in
`tier1_v1_6_0_consolidated_falsification_followup_report.md`.

## Follow-ups

1. Jonathan Oh reviews the draft PR; only a later approved merge may close #82.
2. After merge, run the separate v1.6.0 tag/GitHub/PyPI/fresh-install release
   checklist. This task intentionally does not perform it.
3. Keep performance issue #87 separate from correctness closeout.
4. Re-run the blocked external peer/adversarial/verifier seats if tenant policy
   changes; until then, never market this lifecycle as strict P3.
5. Report the llm-dev v2 adopter D.4 fixture-root limitation upstream; this
   deliverable intentionally retains manifest contract 1.14.0 rather than
   editing framework internals.

## Evidence-honesty statement

The implementation is approved for a draft PR, not for autonomous release.
Provider-limited reviews are useful code evidence but not independent-family
proof. The expected non-zero lifecycle status, D.5 identity disclosures, and
maintainer-review boundary preserve that distinction.
