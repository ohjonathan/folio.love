---
id: folio-latest-model-policy-v1-6-0-D.2-codex-peer
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.2
role: peer
family: codex
evidence_labels_used:
  - direct-run
  - static-inspection
status: completed
provider_limited_fallback: true
strict_p3_gap: "Tenant policy blocks external-family repository review; Codex is the authorized same-provider fallback."
canonical_p3_evidence: false
fallback_authorization_ref: "user authorization on 2026-07-15 to use provider-limited-review-exception for this PR"
---

# Peer Review — folio-latest-model-policy-v1-6-0 / D.2 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `user authorization on 2026-07-15 to use provider-limited-review-exception for this PR`.
> Strict-P3 gap: `Tenant policy blocks external-family repository review; Codex is the authorized same-provider fallback.`
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Completeness check

The implementation covers the requested command surface and the principal
architecture: base-install PPTX extraction, the fixed preflight report,
`doctor`, command-scoped convert/batch/ingest preflight, prepared-client reuse,
credential cohorts, provider model checks, setup publication, legacy `.ppt`
text extraction, documentation, and packaging validation are all present.

The initial review found three Major gaps. Post-fix inspection and focused
direct runs close all three: every callable route profile now participates in
dynamic-alias cache policy, non-definitive exact-lookup failures retain an
`inconclusive` outcome when a bounded list cannot confirm the model, and ingest
metadata records policy version plus the effective model's semantic class.

## 2. Diagram-prose cross-reference

| Diagram component | In prose? | Implementation component | Represented in code? |
|---|---|---|---|
| CLI command router | yes, §§4.5–4.7 | `folio/cli.py` | yes |
| Command preflight service | yes, §4.4 | `folio/preflight.py` | yes |
| Config and credential-cohort resolver | yes, §4.2 | `folio/config.py` | yes |
| Provider adapters and model policy | yes, §§4.1, 4.3 | `folio/llm/providers.py`, `folio/llm/model_policy.py` | yes |
| Frozen prepared route | yes, §§4.4, 4.6 | `PreparedLLMRoute` and converter/ingest injection seams | yes |
| Converter and ingest downstream stages | yes, §4.6 | `folio/converter.py`, `folio/ingest.py`, `folio/pipeline/*` | yes |
| Setup profile validator and safe publisher | yes, §4.7 | `folio/setup.py` | yes |
| Output and audit metadata | yes, §§4.1, 4.6 | conversion and ingest frontmatter paths | yes |

The architecture's components and edges are implemented. The original P-1 and
P-3 inside-component policy/audit gaps are closed without changing the
diagrammed boundaries.

## 3. Quality assessment

The central design is strong. `PreflightReport` freezes one decision and one
prepared route, and the converter/ingest paths consume the pre-created clients
instead of reconstructing credentials or providers downstream. The resulting
run/skip/fail split is readable and the tests exercise the highest-risk
fail-closed and zero-subsequent-call behavior.

The setup path is also well-factored: profile-only validation is separate from
source/local-dependency checks, secret input stays off the command line, and
the publication code has focused tests for symlinks, tracked files, permissions,
atomic replacement, cleanup, and gitignore behavior.

The fixes preserve that design. Cache behavior is now computed once from the
primary and the complete usable fallback route, then propagated unchanged to
Pass 1, diagram extraction, and Pass 2. Provider lookup preserves uncertainty
unless an explicit HTTP 404 establishes absence, while a bounded list can
still positively confirm presence. Ingest computes audit semantics from the
effective provider/model, so fallback provenance is represented accurately.

## 4. UX review

The CLI copy is clear and consistent: degraded output says that analysis was
skipped and remains flagged, strict mode says no output was created, setup
success points users to `folio doctor`, and the legacy `.ppt` limitation is
visible. JSON output uses safe, structured records rather than raw provider
exceptions.

The post-fix provider outcome is now faithful to the evidence: a transient or
otherwise non-definitive exact-lookup failure plus a bounded-prefix miss is
shown as inconclusive, while an explicit 404 remains unavailable. This avoids
misleading users without weakening strict readiness behavior.

## 5. Issues found

### Blocking (Critical)

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| — | No blocking Peer finding was identified. | — | — | — | — |

### Should-fix (Major)

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| P-1 (closed) | The converter now derives `force_analysis_miss` from the primary plus every usable fallback and passes the result to Pass 1, diagram extraction, and Pass 2. The regression test uses a stable primary with a `gemini-2.5-latest` prepared fallback and asserts `force_miss is True` at all three stage boundaries. Existing stage implementations skip cache reads when this flag is true. | `folio/converter.py:754-770,809-829,898-922,962-986`; `tests/test_converter_integration.py:199-313`; `folio/pipeline/analysis.py:1250-1251,1780-1781`; `folio/pipeline/diagram_extraction.py:1496,1569` | direct-run + static-inspection | `TestCommandPreflightEnforcement::test_run_reuses_frozen_clients_across_all_llm_stages` passed in the five-test closure run. | Closed. |
| P-2 (closed) | Exact lookup errors are now classified without inspecting response bodies. Only an explicit HTTP 404 sets definitive absence; otherwise a bounded-prefix miss is `inconclusive`, while finding the exact ID in the list is still `available`. Tests cover non-definitive failure, target beyond record 20, explicit 404, bounded record count, and Google first-page-only behavior. | `folio/llm/providers.py:221-230,275-323`; `tests/test_llm_providers.py:785-845,1065-1113,1153-1176` | direct-run + static-inspection | Both the non-definitive-prefix and explicit-404 OpenAI tests passed in the five-test closure run; the complete provider file passed in the 179-test focused run. | Closed. |
| P-3 (closed) | Ingest metadata now writes `MODEL_POLICY_VERSION` and classifies the effective provider/model, so successful fallback, truncation, and preflight-skip records retain auditable policy identity. Tests assert these fields for skip, fallback execution, and truncated output. | `folio/ingest.py:317-345`; `tests/test_ingest_integration.py:153-186,275-336,356-433` | direct-run + static-inspection | The skip and fallback-execution ingest tests passed in the five-test closure run; the complete ingest integration file passed in the 179-test focused run. | Closed. |

#### Reachability gaps

| Rule family | End-to-end trigger present? | Evidence / gap |
|---|---|---|
| Fixed source/dependency/renderer checks and `run|skip|fail` mapping | yes | `tests/test_preflight.py`, `tests/test_cli_doctor.py` |
| Credential cohort and fail-closed gateway validation | yes | `tests/test_config.py`, `tests/test_llm_providers.py`, `tests/test_preflight.py` |
| Zero downstream provider calls after skip/fail | yes | `tests/test_converter_integration.py`, `tests/test_ingest_integration.py`, batch/CLI tests |
| Setup hidden input and crash-safe publication rules | yes | `tests/test_cli_setup.py` |
| Primary dynamic-alias classification | yes | `tests/test_preflight.py:367-377` |
| Dynamic-alias fallback cache invalidation | yes | `tests/test_converter_integration.py:199-313` reaches a dynamic prepared fallback and asserts forced misses across all three cache-bearing stages. |
| Bounded model lookup when exact retrieval is non-conclusive | yes | `tests/test_llm_providers.py:810-835,1091-1113` covers a target beyond the bounded prefix and a non-iterated next page; explicit 404 tests preserve unavailable behavior. |
| Policy identity in ingest audit metadata | yes | `tests/test_ingest_integration.py:153-186,275-336,356-433` covers skip, effective fallback, and truncation metadata. |

### Minor

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| — | No minor Peer finding remains after the post-fix review. | — | — | — | — |

## 6. Positive observations

- The focused implementation suite passes with broad coverage across doctor,
  setup, config, providers, converter, ingest, text extraction, normalization,
  model policy, and packaging.
- Prepared clients and complete credential cohorts preserve enterprise gateway
  routing and avoid downstream environment re-resolution.
- Optional degraded operation remains deterministic and explicitly flagged,
  while `--require-llm` rejects output before creation.
- Provider results and doctor JSON exclude raw exception bodies, credentials,
  endpoints, and provider payloads.
- Setup publication has unusually good filesystem-safety coverage, including
  symlink refusal, atomic writes, mode `0600`, and gitignore enforcement.
- The v1.5.2 truncation behavior remains distinct from preflight unavailability.
- The three original Major findings now have focused regression coverage at
  the policy boundary where each defect occurred.
- The Phase-D test-blessed-divergence grep found no suspicious comments,
  xfails, or negative assertions matching the mandated patterns.

## Verdict

Approve

P-1, P-2, and P-3 are closed by direct-run and static evidence. No blocking,
Major, minor, reachability, or test-blessed-divergence finding remains within
the Peer lens. The implementation is ready to proceed to the remaining
mechanical and human review gates. This warning-only artifact does not certify
strict-P3 closure.

## 8. Notes

Reviewed branch `codex/folio-latest-model-policy-v1-6-0` at HEAD
`e5232968123ee60ffaaeae891c350b0dc09b13ed` with the uncommitted v1.6.0
implementation tree present.

Initial direct-run evidence:

- Focused manifest suite: `536 passed, 2 skipped in 16.08s`.
- Bounded-list reproduction: Google exact lookup raised a generic runtime
  error; the configured model was record 21; the adapter returned
  `unavailable` after recording only 20 records.

Post-fix closure evidence:

- `tests/test_converter_integration.py tests/test_llm_providers.py
  tests/test_ingest_integration.py`: `179 passed, 2 skipped in 16.42s`.
- Five named P-1/P-2/P-3 closure tests: `5 passed in 0.09s`.
- Mandatory Phase-D blessing-test greps completed with no matching output.

No implementation files were changed by this reviewer. No external-family or
strict-P3 evidence claim is made.
