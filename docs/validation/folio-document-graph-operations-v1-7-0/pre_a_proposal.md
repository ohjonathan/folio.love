---
id: folio-document-graph-operations-v1-7-0-pre-a-proposal
deliverable_id: folio-document-graph-operations-v1-7-0
phase: "-A.source"
role: proposal-author
family: claude-opus
status: proposed
---

# Pre-A proposal — Folio v1.7.0 document graph operations

## Recommendation

Proceed to Phase A. Implement the approved read-only document-graph query slice
(PR #89): active-engagement scope resolution, an in-memory directed multi-edge
projection over canonical state, `folio graph explain`, directed `folio graph
path`, and bounded relation-aware `folio graph affected`, plus a supersedes-cycle
health finding.

## Problem and evidence

Folio has a canonical relation layer (`depends_on`, `draws_from`, `impacts`,
`supersedes`, `relates_to`, `instantiates`) written by direct frontmatter,
`analysis init`, `digest`, and `links confirm`, and a health-only `graph`
surface (`status`, `doctor`). There is no way to read a document's one-hop
context, trace a directed dependency path, or compute a bounded reverse impact
set. The Graphify lessons report (PR #89) approves a read/traversal slice to
close that gap.

## Goals

- Deterministic, byte-identical, no-write graph queries over canonical state.
- Preserve canonical-state, trust, privacy (cross-client), review, and
  cross-client boundaries.
- Reproduce the 14 frozen Tier-4 scenario oracles exactly.

## Explicit non-goals

Proposal overlays; `graph query`; semantic search; entity/org traversal;
relation-capture; automatic proposals; structured-evidence migration;
persistence/caching/incremental builds; `affected --changes/--stale`;
communities/centrality; `folio ready`; lineage/history; review queues;
adjudication; briefs; claim-level impact; MCP/server/HTML/GraphML.

## Accepted risk (demand)

Tier-4 graph-traversal demand is **NOT EVALUATED** (the real corpus is a
pre-curation capture vault with zero dependency edges). The product owner
accepts this risk and authorizes implementation. This proposal does **not**
claim demand is established; correctness tests prove behavior, not demand.
Issue #92 (relation-authoring adoption) remains open and is not closed here.

## Security and privacy constraints

Read-only over frontmatter + `registry.json`; no writes of any kind; no reads of
proposals, semantic-discovery state, document bodies, `entities.json`, or
external corpora; no LLM calls; no new dependency; cross-client traversal
impossible; cross-client incoming metadata never disclosed.

## Acceptance outline

The 14 Tier-4 scenarios plus required determinism, no-write, boundary, bounds,
and structured-error tests; full credential-free suite green; version 1.7.0.

## Open questions

### must-resolve-pre-A
- None. The direction and boundaries are frozen by the controlling prompt.

### resolve-during-A
- Precise JSON envelope key order and per-command `result` shapes (spec §10).
- Canonical hub-hidden-set definition reconciling the two prior oracle scripts.

### defer
- Whether the hub threshold should be corpus-derived (kept provisional at 50).
- Global-reference (unscoped) inclusion policy (GT-AFF-04 remains deferred).
