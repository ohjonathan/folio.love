---
id: folio-latest-model-policy-v1-6-0-claude-falsification-followup
deliverable_id: folio-latest-model-policy-v1-6-0
phase: post-D.6
role: external-falsification-followup
family: claude
status: complete_for_draft_pr_review
provider_limited_fallback: false
canonical_p3_evidence: false
---

# Claude falsification follow-up for PR #88

> **Superseded adjudication notice (2026-07-16):** Claude's later consolidated
> comment `issuecomment-4998300561` falsified this follow-up's decision to keep
> 4.6 as Folio's current default and exposed two env-writer defects. The direct
> vendor retirement-table hop documented below remains accurate, but the
> current Folio policy deliberately chains it to Sonnet 5. See
> `consolidated_falsification_followup.md` for the current closure record.

**Review:** `pullrequestreview-4714438046`
**Run date:** 2026-07-16
**Unresolved threads inspected:** 3

## Outcome

All three findings were reproduced and adjudicated. One was accepted in full
and two were accepted in part. The applicable defects and migration hazards are
corrected with direct regressions. Requested remedies that contradicted primary
Anthropic lifecycle evidence or the approved v1.6 graceful-degradation contract
were not applied.

## Finding-by-finding adjudication

| Finding | Verdict | Correction |
|---|---|---|
| One bad `batch` glob match aborts healthy files | Accepted | Batch now partitions missing/dangling, stat-failed, non-file, and unsupported entries before hashing and the one shared preflight. Each is reported and counted; healthy survivors continue; an all-invalid selection performs no preflight or conversion. Hash-read failure remains per-file non-fatal after structural validation. |
| Retired Anthropic IDs can rank as stable suggestions; lifecycle table is incomplete | Partially accepted | Retired/deprecated IDs are no longer semantically stable or suggestion candidates. Added retired Opus 4 and deprecated Opus 4.1 with exact IDs, states, dates, and Opus 4.8 guidance. Added `model_deprecated` to the stable reason-code contract. |
| A copied v1.5 gateway field causes a misleading ready result | Partially accepted | The upgrade hazard is now explicit in README, CHANGELOG, the setup guide, doctor copy, remediation records, and an exact copied-config regression. The route remains fail-closed with zero provider construction. Default mode deliberately returns safe degraded `skip`; strict mode returns fatal `fail`. |

## Corrections to requested remedies

### Sonnet 4 retirement guidance

Anthropic's official [model deprecations table](https://platform.claude.com/docs/en/about-claude/model-deprecations)
maps exact retired ID `claude-sonnet-4-20250514` to
`claude-sonnet-4-6`. The separate [migration guide](https://platform.claude.com/docs/en/about-claude/models/migration-guide)
describes Sonnet 5 as a newer migration option and documents request-shape
changes; it does not replace the exact lifecycle-table mapping. The policy
therefore keeps 4.6 as its curated active compatibility default and exact
Sonnet 4 retirement suggestion. Folio does not claim that this is the newest
generation and never silently rewrites an explicit configured ID.

### Default gateway readiness

The approved Phase-A contract defines `ready` as permission for the command to
proceed under the requested strictness, not as LLM availability. A missing or
invalid configured gateway therefore produces `llm_mode: skip`, ready true,
and flagged degraded output by default; `--require-llm` produces `llm_mode:
fail`, ready false, and no output. Both modes reject the gateway before provider
construction and never route publicly. Changing default gateway failure to
fatal would break the user-approved graceful non-LLM requirement. Human doctor
output now says `Ready under current policy` and labels applicable skip as
`degraded`; documentation makes `llm_mode` authoritative.

The v1.5 example did ship uncommented `base_url_env` fields while calling the
URLs optional. v1.6 now documents the required migration: set the named URL in
the same credential cohort to retain the gateway, or remove/comment the field
to intentionally select the public endpoint. The preflight remediation names
the exact configured environment variable and both safe choices on every run.

## Direct regression evidence

- Mixed broad-pattern batch, dangling/default-pattern batch, stat failure,
  directory match, and all-invalid batch behavior.
- Exact retired/deprecated lifecycle classification, warning, replacement, and
  provider-list suggestion filtering.
- Exact v1.5-shaped copied gateway config in default and strict modes, including
  zero provider resolution after gateway rejection.
- Human doctor `ready`/`llm_mode` disambiguation.
- Existing unavailable, explicit-model preservation, one-probe, and degraded
  output contracts remain in the full suite.

## Review-thread boundary

The user authorized implementation and push to the existing draft PR, but did
not explicitly authorize replying to or resolving another reviewer's threads.
The threads remain for Claude or the maintainer to re-evaluate against the new
commit and this evidence.

## Aggregate gate

Manifest conformance passed 4/4 and the final llm-dev aggregate preflight
passed all 20 checks, including full tests, clean-wheel PPTX extraction, scope,
secret hygiene, cardinality, and lifecycle-artifact prerequisites. GitHub CI on
code-bearing commit `7161eed` also passed both Actions jobs: Python 3.10 and
Python 3.13. The PR remains draft for maintainer review.

## Consolidated-review correction

This first follow-up is retained rather than rewritten because it is evidence
of the exact provider-limited adjudication the external review later broke.
Its Sonnet-default rejection and implied code-readiness conclusion are no
longer current. Policy `2026-07-16.2`, request-shape/SDK compatibility, complete
env-record terminator handling, explicit doctor JSON degradation, v1.5 config
coverage, PDF test isolation, and the new validation quartet supersede them.
