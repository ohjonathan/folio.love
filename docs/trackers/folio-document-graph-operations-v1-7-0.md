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
| A | claude-opus | complete | `docs/validation/folio-document-graph-operations-v1-7-0/phase_a_spec.md`; `docs/specs/v1.7.0_folio_document_graph_operations_spec.md` | Spec v1.1 reconciles the normative contract with current source and the 14 Tier-4 oracles (§13 B.1 consolidation) | 2026-07-18 |
| B.1 | review board | complete | `review-board/*-B.1-*.md` | Four independent Claude-family seats; all "Request changes"; convergent findings (candidate sort, alt-count, cycle normalization, cross-client leak, exclusion precedence) | 2026-07-18 |
| B.2 | review board | complete | `review-board/*-B.2-*.md` | Re-review of spec v1.1 §13; all four seats Approve | 2026-07-18 |
| B.3 | claude-opus | complete | `*_B.3_canonical_verdict.md` | Approve for implementation; no preserved blockers | 2026-07-18 |
| C | claude-opus | complete | `graph_scope.py`/`graph_projection.py`/`graph_queries.py`, graph.py + cli.py, version 1.7.0 | All 14 gold oracles reproduced; focused suite green | 2026-07-18 |
| D.1 | claude-opus | complete | `d1_local_review.md` | Local contract review; Approve for D.2 | 2026-07-18 |
| D.2 | review board | complete | `review-board/*-D.2-*.md` | Four independent seats; FOUR genuine blockers found (digest-endpoint, frontmatter-authoritative scope, aggregation double-count, corrupt-registry) | 2026-07-18 |
| D.3 | claude-opus | complete | `*_D.3_canonical_verdict.md` | Approve for draft PR; no preserved blockers | 2026-07-18 |
| D.4 | claude-opus | complete | `d4_fix_summary.md` | All four blockers + should-fixes fixed and regression-tested; full suite 2481 passed | 2026-07-18 |
| D.5 | review board | complete | `review-board/*-D.5-*-verifier.md` | Three verifier sessions confirmed the fixes with direct-run evidence | 2026-07-18 |
| D.6 | claude-opus | complete | `d6_final_approval.md` | Code gate PASS; gate-preflight 18/18; lifecycle provider-limited INCOMPLETE (expected); draft-PR-only approval | 2026-07-18 |
| E | claude-opus | complete | `phase_e_retro.md` | Retrospective captured | 2026-07-18 |
| validation | claude-opus | complete | `docs/validation/tier1_v1_7_0_document_graph_operations_{report,session_log,chat_log,prompt}.md` | Mandatory validation quartet complete | 2026-07-18 |
| handoff | claude-opus | review-ready | Draft PR #94 for `feature/folio-document-graph-operations-v1-7-0` (base `main`) | gate-preflight --all 18/18 PASS; verify-lifecycle provider-limited INCOMPLETE (disclosed); no merge, tag, publish, or Issue #92 close; maintainer review is the gate | 2026-07-18 |
| corrective | claude-opus | complete | `folio/graph_queries.py`; `tests/test_graph_queries_unit.py`; d4/report/session updates | Fixed 3 PR-review blockers (hub-threshold enforcement in `path` + `affected` consistency; missing/malformed registry → `registry_corrupt`; `affected` alternate = same-min-length). +13 regression tests; focused 108, full 2494/5; gate-preflight --all 18/18; no scope added; PR #94 kept draft, Issue #92 open | 2026-07-18 |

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
