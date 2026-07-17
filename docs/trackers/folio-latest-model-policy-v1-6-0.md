# folio-latest-model-policy-v1-6-0 — Tracker

Mode: `framework lifecycle` with `spec-first` implementation sequencing and
`provider_limited_fallback` evidence. Strict P3 is not certified because the
tenant policy blocks third-party repository transmission.

Loaded: `ontos_context_map`, `doc_02_product_requirements_document`,
`doc_04_implementation_roadmap`, `folio_ontology_architecture`,
`tier3_kickoff_checklist`, `folio_enrich_spec`,
`folio-latest-model-policy-v1-6-0 manifest`, and
`folio-latest-model-policy-v1-6-0 tracker`.

| Phase | Owner | Status | Artifact | Evidence | Timestamp |
|-------|-------|--------|----------|----------|-----------|
| 0.scaffold | codex | complete | `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml` | Original lifecycle scaffold retained and expanded from model-policy-only scope | 2026-07-15 |
| 0.activation | codex | complete | `AGENTS.md`; `Ontos_Context_Map.md`; repo-local llm-dev v2 bundle | `ontos activate` returned usable-with-warnings; Tier-1 context and task-critical docs read; `scripts/llm-dev doctor --manifest …` PASS | 2026-07-15 |
| 0.scope-audit | codex | complete | `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml` | Contract restamped `1.14.0`; `scripts/llm-dev verify …` 4/4 PASS; `review-seats --check` PASS with 18 sessions; `gate-preflight … --category scope` PASS 2/2; strict-P3 commands captured | 2026-07-15 |
| 0.fallback-auth | user | complete | `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml` | User explicitly authorized `provider-limited-review-exception`; strict P3 remains uncertified and PR review is the human gate | 2026-07-15 |
| -A.source | codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md` | Separate same-provider authoring session produced the issue-82 reliability proposal; user-approved gateway-skip correction incorporated before review | 2026-07-15 |
| -A.proposal | gpt | complete | `docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal_review.md` | Two-lens verdict: Proceed to Phase A; provider defaults and legacy-PPT fallback resolved; warning-only evidence, no strict P3 claim | 2026-07-15 |
| A | gpt | complete | `docs/validation/folio-latest-model-policy-v1-6-0/phase_a_spec.md` | Spec v1.4 retains the frozen run/skip/fail design and incorporates consolidated external-review closure: Sonnet 5 effective policy/request compatibility, complete env-record boundaries/repair, explicit JSON degradation, v1.5 load coverage, and host-isolated PDF unit behavior | 2026-07-16 |
| B.1 | review board | complete | `docs/validation/folio-latest-model-policy-v1-6-0/review-board/*-B.1-*.md` | Four warning-only same-provider seats completed; peer/alignment/adversarial requested changes and Product approved; all blockers were incorporated into spec v1.1 | 2026-07-15 |
| B.2 | review board | complete | `docs/validation/folio-latest-model-policy-v1-6-0/review-board/*-B.2-*.md` | All four warning-only same-provider lenses approved spec v1.3 after closure of the tracked-env, JSON-example, call-count, profile-selection, and round-trip-test findings | 2026-07-15 |
| B.3 | codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/folio-latest-model-policy-v1-6-0_B.3_canonical_verdict.md` | Approve; no preserved blockers; provider-limited warning-only evidence with strict P3 false | 2026-07-15 |
| C | gpt | complete | Manifest-scoped runtime, docs, and tests | Model policy, env cohorts, provider preflight, doctor/setup, automatic prepared-route reuse, PPTX packaging, and regressions implemented after B.3 | 2026-07-15 |
| D.1 | codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/d1_local_review.md` | Local contract review completed; later D.2 misses are preserved transparently in the correction note | 2026-07-15 |
| D.2 | review board | complete | `docs/validation/folio-latest-model-policy-v1-6-0/review-board/*-D.2-*.md` | Four authorized warning-only same-provider lenses; three initially requested changes, all findings fixed and post-fix verdicts Approve | 2026-07-15 |
| D.3 | codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/folio-latest-model-policy-v1-6-0_D.3_canonical_verdict.md` | Approve for D.5/draft PR; no preserved implementation blocker; strict P3 false | 2026-07-15 |
| D.4 | gpt | complete | `docs/validation/folio-latest-model-policy-v1-6-0/d4_fix_summary.md` | Seven canonical finding groups mapped to fixes and direct regressions | 2026-07-15 |
| D.5 | codex + provider-limited substitutes | complete | `docs/validation/folio-latest-model-policy-v1-6-0/review-board/*-D.5-*-verifier.md` | Three direct-run code approvals; Gemini/GLM filenames retain assigned seats while frontmatter truthfully records Codex as actual family; no strict-P3 claim | 2026-07-15 |
| D.6 | codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/d6_final_approval.md` | Code gate PASS; 2358/5 on Python 3.10/3.13/3.14; clean wheel/PPTX PASS; lifecycle `review_pending`; draft-PR-only approval | 2026-07-15 |
| E | codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/phase_e_retro.md` | Production-shape review lesson, metrics, release boundary, and external-family re-adjudication captured | 2026-07-15 |
| post-D.6 falsification | claude + codex | complete | `docs/validation/folio-latest-model-policy-v1-6-0/claude_falsification_followup.md` | Three PR #88 threads reproduced; applicable batch, lifecycle-ranking/coverage, and gateway-migration findings corrected; Sonnet mapping and default gateway fatality adjudicated against primary docs/frozen contract; 2373/5 across Python 3.10/3.13/3.14, wheel PASS, aggregate 20/20, code-bearing CI PASS | 2026-07-16 |
| post-D.6 consolidated falsification | claude + codex | complete for draft PR review | `docs/validation/folio-latest-model-policy-v1-6-0/consolidated_falsification_followup.md`; `docs/validation/tier1_v1_6_0_consolidated_falsification_followup_{report,session_log,chat_log,prompt}.md` | All items in comment `4998300561` implemented at `feb8704`; focus 423/2, full 2438/5 on local/3.10/3.13, wheel PASS with Anthropic 0.117.0, manifest 4/4, scope 2/2, aggregate 22/22; GitHub Actions runs `29559576734` and `29559579300` PASS on Python 3.10/3.13 | 2026-07-16 |
| validation | codex | complete | `docs/validation/tier1_v1_6_0_model_policy_setup_preflight_{report,session_log,chat_log,prompt}.md` | Mandatory validation quartet complete; failed attempts and credential cleanup recorded | 2026-07-15 |
| handoff | codex | review-ready | Draft PR #88 for `codex/folio-latest-model-policy-v1-6-0` | Falsification follow-up pushed and code-bearing CI green; user review remains required; no merge, tag, publish, or direct issue close | 2026-07-16 |

## Phase 0 scope audit

- Issue #82 is one cross-cutting release surface: the model policy, setup
  workflow, doctor output, automatic preflight, credential cohort semantics,
  enterprise gateway fail-closed behavior, and base PPTX dependency must share
  a single approved design.
- Preflight must run before output creation and at most once per command run.
  Optional LLM failure degrades visibly and suppresses later provider calls;
  `--require-llm` makes it fatal.
- Explicit model IDs are never changed automatically. Provider lookup/listing
  is bounded and returns at most three advisory suggestions.
- The top-level env file is profile-scoped: a process-environment API key makes
  the entire profile use the process cohort, preventing a gateway URL from the
  env file from being mixed with that key.
- Validation must include the full suite, Python 3.10 and 3.13 CI, a clean
  wheel install, a generated real PPTX, and the four required validation docs.

## Framework compatibility risk

The repository uses the llm-dev v2.0.0 wrapper, but this adopter manifest is
intentionally stamped `1.14.0`. The v2.0.0 EH-15-A D.4 regression verifier
currently resolves registered fixtures against the framework checkout rather
than the adopter root, so a Folio test fixture cannot honestly satisfy it
without editing forbidden framework internals. The latest pre-v2 contract
retains strict-P3 receipt and dispatch hardening while avoiding that false
closure condition. This limitation should be reported upstream separately; it
does not relax Folio's own regression, test, or validation gates.
