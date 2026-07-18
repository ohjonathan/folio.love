---
id: folio-latest-model-policy-v1-6-0-D.2-codex-alignment
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.2
role: alignment
family: codex
evidence_labels_used:
  - static-inspection
  - direct-run
  - credential-free-tests
  - real-sdk-shape-probe
  - scope-verification
reference_documents_consulted:
  - docs/validation/folio-latest-model-policy-v1-6-0/phase_a_spec.md
  - docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md
  - docs/validation/folio-latest-model-policy-v1-6-0/folio-latest-model-policy-v1-6-0_B.3_canonical_verdict.md
  - docs/validation/folio-latest-model-policy-v1-6-0/d1_local_review.md
  - docs/validation/folio-latest-model-policy-v1-6-0/review-board/folio-latest-model-policy-v1-6-0-D.2-codex-peer.md
  - docs/validation/folio-latest-model-policy-v1-6-0/review-board/folio-latest-model-policy-v1-6-0-D.2-codex-adversarial.md
  - docs/validation/tier1_v1_6_0_model_policy_setup_preflight_report.md
  - docs/specs/v0.4.0_multi_provider_llm_support_spec.md
  - frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks the configured external reviewer families
canonical_p3_evidence: false
fallback_authorization_ref: user authorization on 2026-07-15 to use provider-limited-review-exception for this PR
post_fix_review: true
status: completed
---

# Alignment Review — folio-latest-model-policy-v1-6-0 / D.2 / codex

> **Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> This same-provider review was authorized by the user on 2026-07-15. It is
> not external-family evidence, does not certify strict-P3 closure, and does
> not replace the maintainer's review of the draft PR.

## Outcome

**Approve for maintainer review in a draft PR.** The post-fix tree closes all
five findings from the initial alignment pass and the Google auto-pagination
blocker reproduced by adversarial review. The corrected implementation matches
Phase A v1.3, the issue #82 roadmap, and manifest scope. Focused and complete
credential-free suites pass, and direct probes using the production Google SDK
shapes confirm both runtime truncation and one-page listing behavior.

## 1. Architecture compliance

| Component boundary | Result | Post-fix evidence |
|---|---|---|
| Central model policy | pass | One dated registry owns defaults, semantic classes, retirement warnings, and advisory ranking. |
| Complete credential cohorts | pass | Process presence selects the process cohort; env-file values are profile-scoped and never mixed into runtime credentials. |
| Structured provider preflight | pass | Exact lookup distinguishes safe explicit 404 from inconclusive failures; bounded lists can confirm presence but not infer absence from a prefix. |
| One-page Google lookup | pass | Google `Pager.page` is inspected directly; the auto-paging iterator is never consumed. |
| Command-scoped route freeze | pass | One primary and usable fallback set is prepared per command and reused downstream. |
| Skip/fail circuit breaker | pass | No provider-bearing stage is reachable after the immutable report rejects the route. |
| Source-specific local checks | pass | Only capabilities selected by `_SourceNeeds` are inspected; fixed skip records require no irrelevant probe. |
| Setup/source separation | pass | Setup uses profile-only validation and retains hidden-input, redaction, Git, atomic-write, and mode-0600 protections. |
| Runtime truncation boundary | pass | Anthropic, OpenAI, and Google normalize provider-native output-limit signals before orchestration. |

The architecture diagram's two critical branches are now faithful in code:
non-definitive model lookup reaches `model_lookup_inconclusive`, and Google
`FinishReason.MAX_TOKENS` reaches discard/retry/escalation/fallback rather than
ordinary parsing.

## 2. Roadmap alignment

| Roadmap commitment | Assessment | Evidence |
|---|---|---|
| Plain base install supports PPTX extraction | aligned | `markitdown[pptx]>=0.1`; clean-wheel real-PPTX smoke is recorded as passing. |
| Stable `folio doctor` and shared preflight | aligned | Fixed `1.0` envelope, twelve ordered checks, and one command-scoped prepared route. |
| Graceful LLM skip and opt-in `--require-llm` | aligned | Skip/fail enforcement and visibly degraded output tests pass. |
| Structured, bounded provider model lookup | aligned | At most one exact lookup plus one list call, 20 current-page records, and three sanitized suggestions. |
| Explicit gateway fails closed | aligned | Complete cohorts and pre-SDK URL validation remain enforced. |
| Safe interactive setup | aligned | Existing process-only gateways migrate privately when the provider/base option is preserved. |
| Model-policy/preflight audit trail | aligned | Conversion and ingest record policy version, semantic class, and preflight state. |
| Dynamic aliases avoid cross-run cache reuse | aligned | A dynamic primary or callable fallback forces misses across pass 1, diagram, and pass 2 caches. |
| Source-specific local readiness | aligned | Inapplicable extractors, Poppler, and renderer are not invoked. |
| Preserve v1.5.2 truncation behavior | aligned | Real enum-shaped Google truncation now sets `truncated=True`; orchestration regressions remain green. |
| End at a draft PR for human review | aligned | No merge, tag, publication, or issue closure is authorized by this review. |

## 3. Constraint verification

| Constraint | Result | Notes |
|---|---|---|
| Explicit model IDs remain byte-for-byte and are never substituted | pass | Requests/config retain the configured ID; suggestions are advisory only. |
| Non-definitive exact lookup plus bounded-prefix absence is inconclusive | pass | Direct OpenAI-shaped repro now returns `inconclusive model_lookup_inconclusive 20`. |
| Explicit 404 may report model unavailable without leaking the exception | pass | `_is_definitive_model_not_found` inspects only safe status fields. |
| Google model list remains on the current page | pass | Real SDK Pager probe reports one record and zero hidden page callbacks. |
| Missing/invalid explicit gateway never routes to a public endpoint | pass | Credential and URL validation occurs before SDK construction. |
| Optional LLM failure suppresses later provider calls | pass | Prepared-route circuit breaker is shared by conversion and ingest. |
| Strict LLM rejection creates no output | pass | CLI integration coverage asserts exit 1 and absent output. |
| Audit metadata includes policy and preflight state | pass | Executed, fallback, and preflight-skipped ingest assertions cover the new fields. |
| Existing same-provider setup preserves an omitted process gateway | pass | A complete process-only cohort is carried privately into `.folio.env` publication. |
| Inapplicable local capabilities are not inspected | pass | Raising sentinels remain untouched for transcript preflight. |
| Google enum-shaped output-limit signals are truncated | pass | Real SDK-shaped and credential-free enum fixtures both produce `truncated=True`. |
| Validation quartet and manifest scope remain intact | pass | All four validation records exist; 67 changed paths pass the scope verifier. |
| Strict P3 is not claimed under provider-limited fallback | pass | Manifest and review artifacts retain `canonical_p3_evidence: false`. |

## 4. Finding closure

### A-1 — Bounded-prefix false unavailability

**Closed.** `_run_model_lookup` now records whether exact lookup returned a
safe, explicit 404. A bounded list still confirms an exact match, but absence
after a non-definitive error returns `inconclusive`; absence becomes
`unavailable` only after definitive not-found evidence. The original
21st-record reproduction now prints:

```text
inconclusive model_lookup_inconclusive 20 gpt-configured
```

Provider tests cover non-definitive prefix absence, explicit 404, exact list
match, sanitization, and list failure.

### A-2 — Missing ingest policy audit fields

**Closed.** Ingest metadata now records `model_policy_version` and
`model_semantic_class` from the effective configured provider/model alongside
preflight and truncation state. Integration assertions cover both skipped
primary output and executed fallback output.

### A-3 — Process-only gateway setup migration

**Closed.** When an unchanged existing profile preserves `base_url_env`, setup
uses the process gateway only when the corresponding process API-key cohort is
complete; otherwise it resolves the env-file cohort and fails if that cohort
is incomplete. The gateway remains excluded from `SetupPlan.__repr__` and is
published with the replacement env-file key. The original process-only repro
now prepares the profile successfully with the gateway hidden from repr.

### A-4 — Eager irrelevant capability inspectors

**Closed.** `_local_checks` now evaluates each extractor, Poppler, and renderer
only when its `_SourceNeeds` flag is true. A transcript regression injects
raising sentinels for every irrelevant local inspector and still produces a
ready `run` report with five stable skip checks.

### A-5 — Google SDK enum truncation

**Closed.** The adapter normalizes `.name`, `.value`, or a legacy string and
then strips an optional enum-class prefix before comparing `MAX_TOKENS`.
A direct `google-genai` probe now prints:

```text
enum FinishReason.MAX_TOKENS truncated True
```

The base suite also carries an enum-shaped fixture so this behavior does not
depend on the optional Google package being installed.

### X-2 — Google Pager crossed the first-page boundary

**Closed.** `_bounded_model_ids` reads `response.page` for Google Pager-shaped
results instead of calling their auto-paging iterator. Unknown non-list Google
iterables are treated as inconclusive without iteration. A production
`google.genai.pagers.Pager` with a next-page token now reports:

```text
outcome inconclusive records 1 reported_calls 2 hidden_page_calls 0
```

The regression test also uses an iterator that raises if consumed.

## 5. Cross-review consistency

The peer review's dynamic-fallback cache finding is also closed in the current
tree: `force_analysis_miss` examines the primary and every callable fallback,
and the converter integration test asserts a `gemini-*-latest` fallback forces
misses in pass 1, diagram, and pass 2. No contradiction remains between the
alignment, peer, adversarial, and product lenses after the correction pass.

## 6. Deviation report

| Divergence | Authority | Severity | Disposition |
|---|---|---|---|
| Direct Python callers are not automatically preflighted | Phase A §§2.2, 4.5, 7 | accepted | Documented compatibility boundary. |
| Same-provider review substitutes for tenant-blocked external families | Manifest exception plus user authorization | warning-only evidence gap | Strict P3 remains false; maintainer PR review retained. |

No unapproved implementation divergence remains.

## 7. Validation evidence

- Post-fix focused provider/ingest/setup/preflight/converter suite:
  `258 passed, 2 skipped`.
- Post-fix complete local suite: `2358 passed, 5 skipped in 22.15s`.
- Real `google-genai` enum-shaped probe: `truncated True`.
- Real `google.genai.pagers.Pager` probe: `hidden_page_calls 0`.
- Original bounded-prefix reproduction now returns `inconclusive` with 20
  inspected records.
- Process-only setup reproduction now preserves the gateway privately.
- `git diff --check`: pass.
- Changed-path scope verification: 67 paths within scope.
- `.env`, `.folio.env`, and `tests/validation/.env` remain absent.

## 8. Issues found after re-review

### Blocking

None.

### Should-fix

None.

### Minor

None.

## Verdict

**Approve for maintainer review in a draft PR.** A-1 through A-5, adversarial
X-2, and the peer dynamic-fallback cache finding are closed with shape-faithful
regressions and direct probes. The implementation is aligned with Phase A v1.3
and the issue #82 release plan. Do not merge, tag, publish v1.6.0, or close the
issue from this warning-only review. Strict P3 remains uncertified and the
maintainer's PR review is still the final human gate.
