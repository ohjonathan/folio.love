# folio-document-graph-operations-v1-7-0 — Tracker

Mode: `framework lifecycle` with `spec-first` implementation sequencing and
`provider_limited_fallback` evidence. Strict P3 is **not** certified: the adopter
route profile forbids transmitting this private repository's content to external
providers, so external-family review diversity (Codex/Gemini) could not be
dispatched and `glm` is absent. Independent Claude-family sessions reviewed and
verified the work (warning-only). The draft PR is subject to maintainer review.

Product-owner authorization (PR #89) proceeds with the approved document-graph
direction while Tier-4 demand remains **NOT EVALUATED** and is retained as an
accepted risk (Issue #92). Implementation correctness does not prove demand.

Loaded: `ontos_context_map`, `doc_02_product_requirements_document`,
`folio_ontology_architecture`, `graphify_lessons_for_folio`,
`tier4_graph_traversal_demand_report`,
`folio-document-graph-operations-v1-7-0 manifest`, and
`folio-document-graph-operations-v1-7-0 tracker`.

| Phase | Owner | Status | Artifact | Evidence | Timestamp |
|-------|-------|--------|----------|----------|-----------|
| 0.scaffold | claude-opus | complete | `frameworks/manifests/folio-document-graph-operations-v1-7-0.yaml` | `scripts/llm-dev new` scaffold replaced with normative v1.7.0 contract | 2026-07-18 |
| 0.activation | claude-opus | complete | `AGENTS.md`; `Ontos_Context_Map.md` | `ontos activate` usable_with_warnings; Tier-1 + task-critical docs read; `scripts/llm-dev doctor` PASS after `git submodule update --init .llm-dev/framework` | 2026-07-18 |
| 0.scope-audit | claude-opus | complete | manifest | `scripts/llm-dev verify` 4/4 PASS; `review-seats --check` exit 0 (18 sessions); `gate-preflight --category scope` pending until code lands | 2026-07-18 |
| 0.fallback-auth | user | complete | manifest `provider_limited_review_exception` | Controlling prompt authorized the documented provider-limited fallback contract; strict P3 uncertified; PR review is the human gate | 2026-07-18 |
| -A.source | claude-opus | complete | `docs/validation/folio-document-graph-operations-v1-7-0/pre_a_proposal.md` | Proposal restates the frozen PR #89 direction and accepted demand risk | 2026-07-18 |
| -A.proposal | claude-sonnet | complete | `docs/validation/folio-document-graph-operations-v1-7-0/pre_a_proposal_review.md` | Verdict: Proceed to Phase A; warning-only provider-limited evidence | 2026-07-18 |
| A | claude-opus | complete | `docs/validation/folio-document-graph-operations-v1-7-0/phase_a_spec.md`; `docs/specs/v1.7.0_folio_document_graph_operations_spec.md` | Spec v1.0 reconciles the normative contract with current source and the 14 Tier-4 oracles | 2026-07-18 |
| B.1 | review board | pending | `review-board/*-B.1-*.md` | Independent Claude-family peer/alignment/adversarial/product seats (provider-limited) | |
| B.2 | review board | pending | `review-board/*-B.2-*.md` | Re-review after blocker closure | |
| B.3 | claude-opus | pending | `*_B.3_canonical_verdict.md` | Canonical design verdict; no preserved blockers | |
| C | claude-opus | pending | Manifest-scoped runtime + tests | `graph_scope`/`graph_projection`/`graph_queries`, cli/doctor edits, version bump | |
| D.1 | claude-opus | pending | `d1_local_review.md` | Local contract review | |
| D.2 | review board | pending | `review-board/*-D.2-*.md` | Independent Claude-family four-seat review of the runnable diff | |
| D.3 | claude-opus | pending | `*_D.3_canonical_verdict.md` | Canonical implementation verdict; no preserved blockers | |
| D.4 | claude-opus | pending | `d4_fix_summary.md` | Fixes for every blocker + required should-fix | |
| D.5 | review board | pending | `review-board/*-D.5-*-verifier.md` | Three verifier seats (claude-sonnet countable; codex/gemini discharged) | |
| D.6 | claude-opus | pending | `d6_final_approval.md` | Final approval after gates + full suite; draft-PR-only | |
| E | claude-opus | pending | `phase_e_retro.md` | Retrospective | |
| validation | claude-opus | pending | `docs/validation/tier1_v1_7_0_document_graph_operations_{report,session_log,chat_log,prompt}.md` | Mandatory validation quartet | |
| handoff | claude-opus | pending | Draft PR for `feature/folio-document-graph-operations-v1-7-0` | No merge, tag, publish, or Issue #92 close | |

## Phase 0 scope audit

- v1.7.0 is one user-facing read/query surface over the canonical document
  graph: scope resolution, in-memory projection, `explain`, `path`, `affected`,
  and a supersedes-cycle health finding must share one approved design.
- The projection is rebuilt in memory every invocation; nothing is persisted.
  No proposals, semantic-discovery state, document bodies, `entities.json`, or
  external corpora are read; no LLM calls are made; no dependency is added.
- Cross-client traversal is impossible; cross-engagement is same-client opt-in.
- Correctness is proven by the 14 Tier-4 scenario oracles plus the required
  determinism, no-write, and boundary tests. Correctness does not prove demand.

## Framework compatibility / evidence note

The repository pins the llm-dev wrapper at `v2.0.0` while this adopter manifest
is intentionally stamped `1.14.0`, matching the established Folio convention (see
`folio-latest-model-policy-v1-6-0`). External-provider review diversity is
harness-blocked by the read-only, cross-provider-forbidding route profile; the
blockage is hash-bound in `external_provider_blockage.md`. This does not relax
Folio's own test, scope, determinism, or validation gates.
