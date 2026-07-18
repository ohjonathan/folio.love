---
id: log_20260717_tier4-graph-traversal-demand-validation
type: log
status: active
event_type: chore
source: cli
branch: docs/tier4-graph-traversal-demand-validation
created: '2026-07-17'
---

# tier4-graph-traversal-demand-validation

## Summary

Built the pre-P0 graph-traversal demand-validation package recommended by merged
PR #89, as a Tier 4 validation run. Documentation and evidence-gathering only — no
graph runtime code, commands, schemas, caches, proposal overlays, or entity
traversal were implemented.

## Goal

Determine whether recurring, real engagement work justifies implementing a narrowly
defined document-graph projection (`explain` / directed `path` / bounded relation-aware
`affected`), by freezing 10–15 representative scenarios with deterministic gold
oracles against an approved corpus.

## Key Decisions

- **Demand gate = `NOT EVALUATED`.** No approved sanitized/retained real-engagement
  corpus was available (confirmed by the operator). Per the task's evidence boundary,
  the run produces the full scenario template + evidence inventory, documents the
  corpus absence as the primary blocker, and makes no `GO`/`NO-GO` recommendation and
  no implementation.
- **Synthetic 22-document fixture corpus** authored for method rehearsal only; banner-labeled
  SYNTHETIC and never counted as demand evidence.
- **14 scenarios (4 explain / 3 path / 4 affected / 3 cross-cutting)**, covering all
  nine required categories, with two deliberate weakener scenarios.
- **Deterministic oracles independently re-verified** by three parallel checkers;
  one drafting error (GT-EXP-02) and two accounting refinements were caught and fixed.
- **Feature branch, not worktree** (checkout was clean on `main`).
- **`scripts/llm-dev doctor` failure recorded, not worked around** — the
  `.llm-dev/framework` submodule is uninitialized; the external repo was not pulled
  (tenant policy + documentation-only scope).

## Alternatives Considered

- Treating the repository fixtures as satisfying the demand gate — **rejected**; the
  task forbids fixtures from independently satisfying the real-demand gate.
- A `NO-GO` verdict — **rejected**; neither "current workflow adequate" nor
  "insufficient relation coverage" could be shown without a real corpus.
- Splitting the scenario package into separate `docs/reports/` files — **rejected** in
  favor of embedding it in the required four-artifact set.

## Impacts

- Adds four `docs/validation/tier4_graph_traversal_demand_*.md` artifacts and
  regenerated Ontos metadata (`Ontos_Context_Map.md`, `AGENTS.md`, this log).
- No runtime behavior changes; no `folio/`, `tests/`, schema, or config files touched.
- Committed locally on the feature branch (SHA reported to the operator). The intended draft PR was not opened: `git push` is
  blocked by the tenant git-guard control (public repo outside the `mckinsey` org) and the
  bypass was not used per operator decision; push + PR are a manual follow-up. Re-running
  the demand gate requires an approved real-engagement corpus (7-item checklist in the report).

## Testing

- `ontos doctor`: 7 passed, 0 failed, 5 (pre-existing) warnings.
- `ontos map --sync-agents`: regenerated map + synced AGENTS.md; 533 docs; no new
  validation warnings on the four artifacts.
- `git diff --check`: clean (no whitespace/conflict markers).
- Markdown links/anchors: all cross-doc links, the PRD `#fr-812…` anchor, and every
  intra-doc fragment resolve.
- Oracle verification: 13/14 MATCH on first pass; GT-EXP-02 corrected; re-reconciled.
- Path/secret/runtime scan: no home-path leak, no secrets, no runtime-file changes.
