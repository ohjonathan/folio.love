---
id: folio-latest-model-policy-v1-6-0-D.5-codex-verifier
deliverable_id: folio-latest-model-policy-v1-6-0
role: verifier
family: codex
phase: D.5
evidence_mode: direct-run
canonical_verdict_consumed: docs/validation/folio-latest-model-policy-v1-6-0/folio-latest-model-policy-v1-6-0_D.3_canonical_verdict.md
fix_summary_consumed: docs/validation/folio-latest-model-policy-v1-6-0/d4_fix_summary.md
clarification_artifacts: []
status: completed
verdict: Approve
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks independent Anthropic, Google, and GLM verifier families; the Codex seat is warning-only
canonical_p3_evidence: false
strict_p3_certified: false
fallback_authorization_ref: frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:471-499
---

# Verification — folio-latest-model-policy-v1-6-0 / D.5 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:471-499`.
> Strict-P3 gap: `tenant policy blocks independent Anthropic, Google, and GLM verifier families; the Codex seat is warning-only`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Verification boundary

The verifier consumed the D.3 canonical verdict, the D.4 fix summary, the
current implementation diff at HEAD
`e5232968123ee60ffaaeae891c350b0dc09b13ed`, the manifest's focused tests and
cardinality assertions, and the repository/GitHub draft-handoff state.

D.3 preserves no implementation blocker. The formal preserved-blocker
pre-fix/post-fix procedure is therefore vacuous. The implementation was never
committed at an intermediate pre-fix SHA, so a truthful Git loader swap cannot
be performed for the already-closed D.2 findings. Their original reproductions
remain in the D.2 artifacts; this D.5 receipt independently inspected the
corrected code and directly ran every named closure regression against the
current tree.

## 2. Per-blocker verification table

| Blocker ID | Original failure reproduced? | Fix addresses it? | Regression test fails pre-fix? | Regression test passes post-fix? | Evidence label |
|---|---|---|---|---|---|
| None preserved by D.3 | Not applicable | Yes; D.3 records all D.2 findings closed | Not applicable; no preserved blocker or committed pre-fix SHA exists | Yes; the closure mapping and full suite pass | direct-run |

## 3. D.2 finding closure verification

| Finding | Independent post-fix check | Observed result | Evidence |
|---|---|---|---|
| P-1 | Stable primary plus prepared `gemini-2.5-latest` fallback; inspect and execute propagation through Pass 1, diagram extraction, and Pass 2 | All three stage calls receive `force_miss=True`; each stage's cache reader is bypassed when true | direct-run + static-inspection |
| P-2 / A-1 | Run bounded lookup after a non-definitive retrieve failure and after explicit status 404 | Non-definitive prefix absence is `model_lookup_inconclusive`; explicit 404 remains `model_unavailable` | direct-run |
| P-3 / A-2 | Run ingest preflight-skip, executed-fallback, and exhausted-truncation paths | All record the dated policy version and the effective model semantic class | direct-run |
| A-3 | Run setup against an unchanged process-selected API-key/gateway cohort | Replacement key and paired gateway migrate together; gateway is absent from `SetupPlan.__repr__` | direct-run |
| A-4 | Run transcript preflight with raising PPTX/PDF/DOCX/Poppler/Office inspectors | Report remains ready in LLM run mode; all irrelevant checks are stable `skip` records and no sentinel is invoked | direct-run |
| A-5 / X-1 | Run an enum-shaped Google `FinishReason.MAX_TOKENS` response | Adapter returns `ProviderOutput.truncated=True` | direct-run |
| X-2 | Run a Google pager-shaped response whose iterator raises if consumed | Only the current page is read; iterator is untouched and outcome remains safely inconclusive | direct-run |

The combined closure command completed with `10 passed in 0.11s`. Static
inspection confirms the regression inputs reach the corrected production
branches rather than test-only shims.

## 4. Regression check

| Smoke check | Result | Evidence |
|---|---|---|
| Manifest-focused doctor/setup/preflight/provider/ingest/converter/packaging suite | pass — `541 passed, 2 skipped in 17.20s` | direct-run |
| Complete credential-free `tests/` suite | pass — `2358 passed, 5 skipped in 19.89s` | direct-run |
| Plain base-wheel install extracts generated real PPTX text | pass — `plain-install-pptx: PASS` | direct-run |
| Manifest schema/P3-declaration/gate-category/artifact-path conformance | pass — 4/4 checks | direct-run |
| Changed-path scope against `origin/main` | pass — 72 changed paths in scope | direct-run |
| Diff whitespace check | pass — exit 0, no output | direct-run |
| Forbidden temporary credential files | pass — `.folio.env` and `tests/validation/.env` absent | direct-run |
| Forbidden-symbol scan | pass — no non-exempt runtime matches; 12 declared manifest-only matches reported as suppressed | direct-run |
| Provider-limited lifecycle status | expected non-pass — exit 1, `review_pending`, receipt inventory not yet present | direct-run |

### Cardinality assertions

| Cardinality assertion | Result | Evidence |
|---|---|---|
| Base dependency contains `markitdown[pptx]>=0.1` | pass | direct-run |
| Doctor and setup commands are registered | pass — 64 tests | direct-run |
| Shared preflight and batch call suppression | pass — 39 tests | direct-run |
| Central model policy and explicit IDs | pass — 15 tests | direct-run |
| Mandatory validation quartet | pass — all four files present | direct-run |

## 5. Scope-lock and secret-hygiene check

- Paths touched outside the manifest's allowed set: none.
- Paths matching the manifest's forbidden path set: none.
- Non-exempt forbidden-symbol matches on runtime surfaces: none.
- Temporary secret files at either forbidden location: none.
- Diff whitespace errors: none.
- Live API credentials or content-bearing provider calls used by this verifier:
  none.

The 12 suppressed forbidden-symbol matches are the manifest's own declarations
of the four scanner patterns, covered by its explicit exemption. No suppression
was silent and no runtime file received an exemption beyond
`tests/test_cli_setup.py`'s declared fixed-sentinel test surface.

## 6. Draft-PR-only boundary

The current work remains uncommitted on
`codex/folio-latest-model-policy-v1-6-0`, whose HEAD equals `origin/main` at
`e5232968123ee60ffaaeae891c350b0dc09b13ed`. The remote feature branch is
absent and GitHub reports no open PR for the current branch.

GitHub does retain historical merged PR #81 with the same reused branch name,
but its head was `7acecb98366677e7410d5ee3057273eadf2f34e1` and it covered the earlier
tracker/manifest scaffold, not this uncommitted implementation. It is not an
open PR for the current tree. Issue #82 remains open, the `v1.6.0` GitHub
release and remote tag are absent, and no merge, tag, publication, or issue
closure has occurred in this verification phase.

The authorized handoff remains: commit and push the reviewed tree, then open a
**draft** PR for Jonathan Oh's human review. This verifier does not authorize
marking that PR ready, merging it, publishing v1.6.0, or closing issue #82.

## Verdict

Approve

The corrected v1.6.0 implementation closes every D.2 finding, passes the
manifest-focused and complete test suites, extracts real PPTX text from a plain
wheel install, and satisfies the current scope, diff, secret, and draft-handoff
checks. It may proceed to the draft PR and maintainer review boundary.

This approval is a warning-only Codex verification of code readiness. The
Codex seat alone—and the provider-limited Codex substitutes for assigned
external seats—does not provide cross-family independence, does not satisfy
strict P3, and must not be represented as strict lifecycle closure.

## 7. Notes

The wheel smoke's first direct invocation used the system Python, which lacks
an executable `build` module. The first `.venv` retry was network-blocked in
the sandbox. Re-running the same script with `.venv` Python and approved PyPI
network access completed successfully; the passing output above is the gating
result.

The provider-limited lifecycle command currently exits 1 because its receipt
inventory has not been authored, which is consistent with the required
`review_pending`/non-strict state at this checkpoint. Manifest conformance alone
does not prove lifecycle execution.

No implementation file was changed by this verifier.
