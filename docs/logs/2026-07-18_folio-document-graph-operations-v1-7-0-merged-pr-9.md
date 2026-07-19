---
id: log_20260718_folio-document-graph-operations-v1-7-0-merged-pr-9
type: log
status: active
event_type: release
source: claude-code
branch: main
created: '2026-07-18'
---

# folio-document-graph-operations-v1-7-0 merged (PR #94)

## Summary

Shipped Folio v1.7.0 document graph operations — read-only `folio graph
explain` / `path` / `affected` over a clean in-memory directed multi-edge
projection of canonical state, plus a `supersedes_cycle` doctor finding.
Implemented under the full framework lifecycle (spec → B design reviews →
implementation → D implementation reviews → validation quartet), then a
corrective pass closing three maintainer-review blockers. Draft PR #94 was
marked ready and merged to `main` (merge commit `5a5258d`); the feature branch
was deleted. Issue #92 remains open (accepted demand risk).

## Goal

Deliver the Graphify-inspired document-graph query slice approved in PR #89 as
one v1.7.0 release, preserving Folio's canonical-state, trust, privacy
(cross-client), review, and cross-client boundaries — proving correctness
against the 14 frozen Tier-4 scenario oracles without claiming market demand.

## Changes Made

- New modules `folio/graph_scope.py`, `folio/graph_projection.py`,
  `folio/graph_queries.py`; `supersedes_cycle` finding in `folio/graph.py`;
  three `@graph.command` subcommands in `folio/cli.py`; version → 1.7.0.
- Graph-envelope JSON schema 1.0 (byte-identical), stable domain error codes,
  exit codes 0/1/2.
- Tests: `tests/graph_fixtures.py` (gold corpus from the frozen oracle),
  `tests/test_graph_queries.py`, `tests/test_graph_queries_unit.py`.
- Lifecycle contract (spec/prompt/manifest/tracker), full review board, and the
  Tier-1 validation quartet.
- Corrective pass: enforced `--hub-threshold` in `path` (+ `affected`
  representative/alternate consistency with the hub-suppressed reachable graph);
  missing/malformed `registry.json` → `registry_corrupt`; `affected`
  alternate count = same-min-length only.

## Key Decisions

- Provider-limited fallback lifecycle: external review providers (Codex/Gemini)
  are harness-blocked by the read-only, cross-provider-forbidding route profile
  and `glm` is absent, so review/verify lenses ran on the author's own Claude
  family in isolated sessions. Strict P3 is **not** certified; `verify-lifecycle`
  reports provider-limited INCOMPLETE by design. Maintainer review was the gate.
- Deterministic full-id keys for candidate sorting and cycle normalization; the
  frozen oracle's short-name display is illustrative (spec v1.1 §13).
- Merge strategy: merge commit (preserve phase-appropriate history), not squash.

## Alternatives Considered

- Forcing `verify-lifecycle` to exit 0 with a strict-P3-shaped receipt inventory
  — rejected as dishonest (same-family review is not cross-provider P3); matched
  the v1.6.0 "provider-limited INCOMPLETE" precedent instead.
- Working in the OneDrive `stanza-prequel/stanza-folio` path named in the
  corrective-pass request — rejected: that is a different repo (the corpus), not
  folio.love; the authoritative branch/HEAD/PR resolved to
  `/Users/Jonathan_Oh/Developer/folio.love`, which was used.

## Impacts

- Adds a user-facing read-only query surface; no persistence, no proposal reads,
  no cross-client disclosure, no new dependency; existing writers and the
  preserved command surfaces unchanged.
- Demand remains NOT EVALUATED (Issue #92, left open) — an accepted risk.

## Testing

- Focused graph suite: 108 passed. Full credential-free suite: 2494 passed,
  5 skipped. All 14 Tier-4 scenarios reproduced.
- `git diff --check` clean; `scripts/llm-dev verify` 4/4; `review-seats --check`
  exit 0; `gate-preflight --all` 18/18; `verify-lifecycle
  --mode provider-limited-fallback` = provider_limited_fallback_incomplete
  (expected/disclosed).
