---
id: folio-latest-model-policy-v1-6-0-D.1-local-review
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.1
role: local-review
family: codex
status: completed
review_basis: current_manifest_scoped_worktree
strict_p3_evidence: false
---

# D.1 local implementation review

## Outcome

Approve for the warning-only D.2 review board. The implementation matches the
approved Phase A v1.3 contracts, remains inside manifest scope, and has no open
code blocker after the fixes recorded below. This review does not replace the
external-family evidence required for strict P3.

## Reviewed surfaces

- Central dated model policy and advisory-only suggestions.
- Literal, profile-scoped `env_file` parsing and complete process/file
  credential cohorts.
- Structured provider model preflight with fail-closed explicit gateways.
- Stable twelve-check `folio doctor` report and `1.0` JSON envelope.
- Safe `folio setup llm` profile merge, hidden secret input, Git protections,
  atomic writes, and mode `0600` secret storage.
- One command-scoped preflight for convert, batch, and transcript ingest, with
  frozen provider clients reused through primary and fallback stages.
- Visible degraded output in optional mode and pre-output failure in
  `--require-llm` mode.
- Plain-install PPTX support, legacy-PPT normalized-PDF text extraction, docs,
  examples, and release metadata.
- Preservation of v1.5.2 truncation rejection, retry, fallback, and
  `analysis_truncated` behavior.

## Contract checks

| Contract | Result | Evidence |
|---|---|---|
| Fixed, sanitized doctor schema | pass | `PreflightReport` requires all 12 IDs in order; CLI/JSON tests cover valid, invalid, strict, degraded, no-source, directory, and empty-source paths. |
| No output before fatal local/LLM failure | pass | CLI integration runs preflight before converter/ingest output; strict tests assert exit 1 and absent output. |
| One probe per command route | pass | batch shares one report across six inputs and renderer retry; prepared clients are reused by analysis, diagram, entity, and interaction stages. |
| Zero downstream calls after skip/fail | pass | degraded conversion/ingest tests and all-blank regression assert no analysis/client reconstruction after the frozen decision. |
| Explicit gateway fails closed | pass | credential cohort and provider tests reject missing/invalid configured gateway values without public-endpoint fallback. |
| Setup secret safety | pass | symlink, indexed/intent-to-add, effective-ignore, hidden-input, redaction, atomic-publication, and permission tests pass. |
| Explicit model IDs preserved | pass | policy and provider tests confirm suggestions are capped at three and never mutate configuration. |
| Base install extracts PPTX | pass | clean-wheel script creates a real PPTX after plain wheel install and finds the sentinel text. |

## Findings and closure

1. The first full local run exposed two renderer tests that still patched the
   historical sandbox staging directory. They were changed to patch the new
   module-level staging root and now pass.
2. The first full local run exposed a Tier-3 lifecycle fixture whose mocked LLM
   path did not account for automatic CLI preflight. The fixture now supplies
   a deterministic run report and passes without weakening production checks.
3. The first Python 3.10 collection run exposed a test-only unconditional
   `tomllib` import. The packaging test now uses the `tomli` fallback and the
   complete 3.10 suite passes.
4. Runtime review identified missing direct coverage for doctor copy, all-blank
   degradation, and actual diagram fallback reuse. Those regressions were added
   and pass.

No blocker, should-fix, or untracked minor remains.

## Validation evidence

- Python 3.14 workspace after D.4: `2358 passed, 5 skipped`.
- Python 3.10 clean environment after D.4: `2358 passed, 5 skipped`.
- Python 3.13 clean environment after D.4: `2358 passed, 5 skipped`.
- Plain wheel install and real PPTX extraction: PASS.
- No live credentials were used or written.

## Verdict

Approve for D.2 and draft-PR validation. Strict P3 remains explicitly false
until genuine external-family evidence exists.

## Subsequent D.2 correction note

The broader D.2 lenses found issues that this local pass did not: bounded model
lookup certainty, dynamic-fallback cache policy, ingest policy metadata,
process-only gateway migration, eager irrelevant inspectors, and Google SDK
finish-reason/Pager shapes. D.4 corrected every finding, and the peer,
alignment, and adversarial artifacts were re-run and changed from Request
Changes to Approve. This note preserves the local review's limitation instead
of retroactively claiming it found those defects.

## Subsequent PR falsification correction note (2026-07-16)

Claude's external review on draft PR #88 found another real cross-component
defect that both D.1 and the provider-limited D.2/D.5 board missed: batch passed
the entire glob result to a union-wide source check, allowing one invalid entry
to abort healthy files. It also found a real retired-model suggestion bug and
the v1.5 gateway-example migration hazard. The applicable paths are corrected
and documented in `claude_falsification_followup.md`; this addendum preserves
the limitation of the earlier local approval rather than rewriting history.
