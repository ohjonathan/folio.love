---
id: folio-latest-model-policy-v1-6-0-D.6-final-approval
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.6
role: final-approval
family: codex
status: completed
verdict: approve_draft_pr_only
provider_limited_fallback: true
canonical_p3_evidence: false
strict_p3_certified: false
---

# D.6 final approval gate

## Decision

**Approve the corrected v1.6.0 tree for commit, push, and a draft PR for
Jonathan Oh's review.** Do not mark the PR ready, merge it, tag or publish
v1.6.0, or close issue #82 from this run.

The implementation gate is PASS. The strict lifecycle gate is explicitly
INCOMPLETE: tenant policy blocked the assigned external families, all substitute
artifacts disclose their actual Codex family, and the provider-limited lifecycle
command remains `review_pending`. Code readiness must not be presented as
strict-P3 certification.

## Inputs consumed

- D.3 canonical verdict with no preserved implementation blocker.
- D.4 fix summary mapping every D.2 finding to code and tests.
- Three D.5 verifier artifacts: one Codex seat and truthful Codex substitutes
  for the assigned Gemini and GLM seats.
- Tier-1 report, chronological session log, chat-log platform exception, and
  validation prompt.
- Manifest scope, gate prerequisites, explicit fallback exception, and
  hash-bound provider-blockage record.

## Gate matrix

| Gate | Result | Final evidence |
|---|---|---|
| D.2 code review | PASS | Peer, alignment, adversarial, and Product verdicts approve after D.4 correction. |
| D.5 code verification | PASS | All three artifacts report code approval and preserve actual-family/strict-P3 caveats. |
| Python 3.10 | PASS | 2358 passed, 5 skipped. |
| Python 3.13 | PASS | 2358 passed, 5 skipped. |
| Python 3.14 | PASS | 2358 passed, 5 skipped. |
| Clean base-wheel PPTX extraction | PASS | Corrected-tree network-enabled final rerun printed `plain-install-pptx: PASS`; sandbox DNS failure is preserved in the session log. |
| Full aggregate preflight | PASS | The final committed-tree candidate passed all 20 cardinality and gate-prerequisite checks after removing host-interpreter ambiguity from the wheel smoke. |
| CI failure reproduction | PASS | Five Linux fixture failures were isolated to mocked-conversion tests that did not bypass renderer preflight; the corrected nodes pass on Python 3.10, 3.13, and 3.14, followed by a green full local suite. |
| Manifest conformance | PASS | Schema, P3 declaration, six gate categories, and artifact placeholders pass 4/4. |
| Focused/cardinality checks | PASS | Doctor/setup, preflight suppression, model policy, version/PPTX dependency, and quartet checks pass. |
| Changed-path scope | PASS | Review verifiers and the final aggregate preflight found no path outside manifest scope. |
| Secret hygiene | PASS | `.folio.env` and `tests/validation/.env` are absent; no live credential was used. |
| Diff hygiene | PASS | `git diff --check` reports no error. |
| Strict lifecycle | EXPECTED INCOMPLETE | `verify-lifecycle --mode provider-limited-fallback` exits 1 with `status=review_pending` because no receipt inventory can truthfully provide the blocked external-family evidence. |

## Implementation acceptance

The final tree satisfies the issue-82 implementation surface:

- plain installation includes PPTX extraction support;
- model defaults and semantic warnings come from one dated registry without
  rewriting explicit IDs;
- doctor provides one stable sanitized readiness contract;
- convert, batch, and transcript ingest run preflight once and reuse the frozen
  route through every provider-bearing stage;
- optional failure skips all later provider calls and flags output, while
  strict failure creates no output;
- configured enterprise gateways and complete credential cohorts fail closed;
- setup preserves existing profiles/routes, handles process-only gateway
  migration, accepts secrets only through hidden input, and publishes safely;
- Google truncation and model listing honor production enum/Pager shapes; and
- v1.5.2 truncation rejection, escalation, fallback, and no-partial-output
  behavior remains green.

## Preserved blockers

None for code readiness or draft-PR publication.

## Evidence limitation and re-adjudication

The assigned Gemini and GLM D.5 filenames identify manifest seats only; their
frontmatter states that Codex actually ran. The same limitation applies to
tenant-blocked peer/adversarial seats in B and D.2. Strict P3 remains false and
must be re-adjudicated with genuine external-family sessions if tenant policy
later permits repository review.

## Release boundary

The PR body may use `Closes #82`, which closes the issue only if a maintainer
later merges the PR. This approval authorizes a **draft PR only**. It does not
authorize merge, tag creation, GitHub release publication, PyPI publication, or
fresh-PyPI verification. Those remain post-review release work.

## Post-approval falsification addendum (2026-07-16)

The original approval was not the final word: Claude's external review on
draft PR #88 found a batch-wide preflight defect, a retired-model suggestion
defect, incomplete Anthropic lifecycle coverage, and a real v1.5 gateway
migration hazard. The applicable findings are now corrected with direct tests.
The earlier “no code blocker” statement is retained as historical evidence of
what the provider-limited board missed, not as a current claim.

Local follow-up validation is green at 2373 passed, 5 skipped on Python 3.10,
3.13, and 3.14, plus clean-wheel PPTX extraction. The aggregate gate passes
20/20, and GitHub Actions passes on Python 3.10 and 3.13 for code-bearing commit
`7161eed`. Draft-PR-only and strict-P3 limitations remain unchanged.

## Consolidated-review addendum (2026-07-16)

Comment `issuecomment-4998300561` found additional code blockers after the
first follow-up: the effective Sonnet target and two Unicode env-writer paths.
It also identified doctor JSON, v1.5 compatibility, and PDF test-isolation
gaps. The original “Preserved blockers: None” line is therefore historical and
falsified, not current evidence. The consolidated follow-up implements every
item and records a new validation quartet. Draft-PR-only scope and the strict-
P3 limitation remain unchanged; current quantitative gate results live in the
consolidated Tier-1 report.
