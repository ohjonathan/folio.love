---
id: folio-latest-model-policy-v1-6-0-D.5-glm-verifier
deliverable_id: folio-latest-model-policy-v1-6-0
role: verifier
family: codex
assigned_family: glm
actual_family: codex
provider_limited_substitute: true
phase: D.5
evidence_mode: direct-run
canonical_verdict_consumed: docs/validation/folio-latest-model-policy-v1-6-0/folio-latest-model-policy-v1-6-0_D.3_canonical_verdict.md
fix_summary_consumed: docs/validation/folio-latest-model-policy-v1-6-0/d4_fix_summary.md
clarification_artifacts: []
status: completed
verdict: Approve
provider_limited_fallback: true
strict_p3_gap: tenant policy blocked the assigned GLM verifier; Codex performed a warning-only substitute verification
canonical_p3_evidence: false
strict_p3_certified: false
fallback_authorization_ref: frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:459-495
---

# Verification — folio-latest-model-policy-v1-6-0 / D.5 / Codex substitute for unfilled GLM seat

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored by Codex as the authorized substitute for the assigned GLM verifier seat under
> `provider-limited-review-exception` per `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:459-495`.
> GLM did not run. Actual family: `codex`; assigned family: `glm`.
> Strict-P3 gap: tenant policy blocked the assigned external-family verifier.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Identity and input boundary

This is a Codex-authored substitute receipt, not a GLM result. The filename
retains the manifest's assigned GLM seat so artifact cardinality remains
traceable, while frontmatter and this warning disclose the actual family.

The verifier consumed, in order:

1. `folio-latest-model-policy-v1-6-0_D.3_canonical_verdict.md`;
2. `d4_fix_summary.md`;
3. the current uncommitted implementation diff at HEAD
   `e5232968123ee60ffaaeae891c350b0dc09b13ed`;
4. the manifest smoke checks, cardinality assertions, and scope rules.

The D.3 canonical verdict preserves no implementation blockers. Therefore the
formal preserved-blocker procedure is vacuous. To verify the code verdict
rather than merely restate it, this session directly executed the regression
mapping for every D.4 correction, the security/gateway slice, real Google SDK
probes, the clean-wheel PPTX smoke, and the complete credential-free suite.

This Codex worker had earlier contributed to the setup implementation and is
therefore not independent GLM evidence. All results below were nevertheless
run fresh in this verifier phase; the substitution remains warning-only.

## 2. Per-blocker verification table

| Blocker ID | Original failure reproduced? | Fix addresses it? | Regression test fails pre-fix? | Regression test passes post-fix? | Evidence label |
|------------|------------------------------|-------------------|--------------------------------|----------------------------------|----------------|
| None preserved by D.3 | Not applicable | D.3 records every D.2 finding closed | Not applicable; there is no preserved blocker | Yes; the D.4 mapping and full suite pass | direct-run |

## 3. D.4 correction verification

| Finding | Post-fix verification | Observed result | Evidence |
|---|---|---|---|
| P-1 | Prepared stable-primary/dynamic-Google-fallback route is reused across pass 1, diagram, and pass 2 with `force_miss=True` | Named converter integration regression passed | direct-run |
| P-2 / A-1 | Explicit 404 remains unavailable; a non-definitive retrieve failure plus bounded-list absence remains inconclusive | Both named OpenAI lookup regressions passed | direct-run |
| P-3 / A-2 | Skip, executed fallback, and exhausted-truncation ingest paths record policy version and effective semantic class | Three named ingest integration regressions passed | direct-run |
| A-3 | Existing process-selected API-key/gateway cohort is migrated together into `.folio.env` without values appearing in object representations | Setup migration regression passed | direct-run |
| A-4 | Transcript preflight does not invoke irrelevant PPTX/PDF/DOCX/Poppler/Office inspectors | Raising-inspector regression passed | direct-run |
| A-5 / X-1 | Production `google.genai.types.FinishReason.MAX_TOKENS` is normalized to truncation | Real SDK printed `FOLIO_TRUNCATED True`; enum-shaped regression passed | direct-run |
| X-2 | Production `google.genai.pagers.Pager` is inspected through its current page without iterator auto-pagination | Real SDK-shaped pager printed `PAGER_RECORD_COUNT 1` and `PAGER_EXTRA_NETWORK_CALLS 0`; pager regression passed | direct-run |

The combined D.4 mapping command completed with `11 passed in 0.12s`.
The two Google failures were also reproduced before correction in the same
worker session (`truncated=False` and one hidden pager request) and now return
the expected post-fix behavior under the same SDK shapes.

## 4. Security, setup, and gateway verification

| Contract | Verification | Result |
|---|---|---|
| Credential cohorts are indivisible | Resolved env-file credentials were exercised for Anthropic, OpenAI, and Google while conflicting process values existed | Passed; no process/env-file mixing |
| Explicit gateways fail closed | Missing gateway and unsafe gateway matrices plus preflight invalid-gateway test | Passed; no public-endpoint fallback and no value disclosure |
| Setup migrates the selected process cohort | Process-only custom key and gateway were replaced into one env-file cohort | Passed |
| Temporary secrets are absent | `test ! -e .folio.env` and `test ! -e tests/validation/.env` | Passed |

The focused security/gateway command completed with `16 passed in 0.06s`.
No credential or live provider content call was used.

## 5. Regression check

| Smoke check | Result | Evidence |
|---|---|---|
| Full credential-free suite | PASS — `2358 passed, 5 skipped in 21.68s` | direct-run |
| D.4 correction mapping | PASS — `11 passed in 0.12s` | direct-run |
| Security/setup/gateway slice | PASS — `16 passed in 0.06s` | direct-run |
| Real Google truncation probe | PASS — enum string `FinishReason.MAX_TOKENS`, `FOLIO_TRUNCATED True` | direct-run |
| Real Google pager probe | PASS — outcome `inconclusive`, call count `2`, record count `1`, hidden next-page calls `0` | direct-run |
| Clean plain-wheel PPTX extraction | PASS — isolated v1.6.0 base install included `python-pptx` and printed `plain-install-pptx: PASS` | direct-run |
| Version and base dependency | PASS — package/runtime `1.6.0`; dependency includes `markitdown[pptx]>=0.1` | direct-run |
| Whitespace check | PASS — `git diff --check` exit `0` | direct-run |
| Provider-limited lifecycle strict-P3 guard | EXPECTED NONZERO — exit `1`, status `review_pending`; no lifecycle receipt inventory existed at verification time | direct-run |

The clean-wheel command's first sandboxed attempt could not resolve PyPI. A
network-enabled rerun of the same script completed successfully; that first
failure was environmental, before a wheel was built or installed.

## 6. Cardinality assertions

| Cardinality assertion | Result | Evidence |
|---|---|---|
| Base install declares the MarkItDown PPTX extra | PASS | direct-run |
| Doctor and setup commands are registered | PASS — `64 passed in 0.70s` | direct-run |
| Shared preflight suppresses duplicate/rejected provider calls | PASS — `39 passed in 0.10s` | direct-run |
| Model policy is centralized and explicit IDs remain verbatim | PASS — `15 passed in 0.02s` | direct-run |
| Validation quartet is present | PASS — report, session log, chat log, and prompt all exist | direct-run |

## 7. Scope-lock and secret check

- Paths touched outside the allowed set: none.
- Scope verifier: `69 changed path(s) within scope`.
- Forbidden temporary credential files: absent.
- `git diff --check`: clean.
- Implementation files changed by this verifier: none.

## Verdict

Approve

The code fixes recorded in D.4 satisfy the D.3 implementation verdict, the
fresh regression and real-SDK probes pass, the clean base wheel extracts a
generated PPTX, and the final credential-free suite is green. Scope and secret
checks also pass.

This is a code verdict from Codex only. GLM did not execute, so this artifact
cannot satisfy the manifest's strict-P3 GLM verifier evidence and cannot be
used to claim strict lifecycle closure. The authorized provider-limited
exception and Jonathan Oh's draft-PR review remain mandatory caveats.
