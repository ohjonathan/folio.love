---
id: tier1-v1-7-0-document-graph-operations-prompt
deliverable_id: folio-document-graph-operations-v1-7-0
type: prompt
status: active
ontos_schema: folio-doc-v1
curation_level: authored
generated_by: folio-document-graph-operations-v1-7-0 lifecycle
---

# Prompt — Tier-1 validation run, Folio v1.7.0 document graph operations

## Objective

Implement and validate the complete Graphify-inspired read-only document-graph
query slice approved in merged PR #89, as one Folio v1.7.0 release: active-
engagement scope resolution, an in-memory directed multi-edge projection over
canonical state, `folio graph explain`, directed `folio graph path`, and
bounded relation-aware `folio graph affected`, plus a deterministic
`supersedes_cycle` health finding.

The product direction is frozen (PR #89). Do not conduct operator interviews,
reopen demand validation, or make implementation contingent on Issue #92 work
packages. The product owner accepts the unresolved Tier-4 demand risk
(NOT EVALUATED) and authorizes specification and implementation. Authorization
does not permit technical scope expansion or weakening Folio's canonical-state,
trust, privacy, review, or cross-client boundaries.

## Required activation

`ontos activate`; read task-critical docs; `scripts/llm-dev doctor`; initialize
the `.llm-dev/framework` submodule; branch from `origin/main`.

## Workspace safety

Work in `folio.love` (not a corpus). Preserve unrelated work. Normal `git push`
only; never `--no-verify`, force-push, or guard bypass. Draft PR only; no merge,
tag, publish, or Issue #92 closure.

## Evidence boundary

Frontmatter + `registry.json` are the only sources of truth; rebuild in memory
every invocation; write no graph/cache/index/telemetry/db/sidecar; read no
proposals, semantic-discovery state, document bodies, `entities.json`, or
external corpora; make no LLM calls; add no dependency; cross-client traversal
impossible.

## Correctness contract

Convert the 14 frozen Tier-4 scenarios in
`tests/validation/tier4_graph_traversal_demand_oracles.py` into executable
product tests, plus the required determinism, no-write, privacy, override,
bounds, and structured-error tests. These prove correctness, not demand.

## Required artifacts (validation quartet)

`docs/validation/tier1_v1_7_0_document_graph_operations_{report,session_log,chat_log,prompt}.md`,
with exact test counts, all 14 scenario results, build measurements,
deterministic-output and no-write proofs, exclusions, and known limitations.

## Delivery

Bump to 1.7.0; update README, CHANGELOG, CLI help; run the full lifecycle
(design + implementation reviews), gates, and full suite; open one draft PR
against `main` linking PR #89 and Issue #92 with the accepted-risk posture
stated.
