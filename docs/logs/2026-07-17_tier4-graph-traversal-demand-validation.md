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
- **Deterministic oracles computed** by a standalone generator
  (`tests/validation/tier4_graph_traversal_demand_oracles.py`), not hand-asserted; its
  verbatim output is preserved as a receipt. An earlier LLM-confirmation pass anchored on
  the draft and **missed** two P1 defects (GT-AFF-02 hub membership, GT-AFF-04 scope) that
  review caught; a subsequent review also caught a cross-engagement endpoint-gate defect
  (GT-PATH-03). All are fixed and reproduced by the generator.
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

- Adds four `docs/validation/tier4_graph_traversal_demand_*.md` artifacts, one standalone
  validation-evidence oracle script (`tests/validation/tier4_graph_traversal_demand_oracles.py`,
  not pytest-collected, stdlib-only), and regenerated Ontos metadata
  (`Ontos_Context_Map.md`, `AGENTS.md`, this log).
- No `folio/` runtime module, product test, schema, or config changed; no product behavior changes.
- Round 1: `git push` was blocked by the tenant git-guard control (public repo), so the
  branch was committed locally pending a manual decision. Round 2: the repo was made
  private, the branch was pushed, and draft PR #90 was opened; maintainer review returned
  six findings (2×P1 oracle fixes, 2×P2, 2×P3), all addressed. Re-running the demand gate
  requires an approved real-engagement corpus (7-item checklist in the report).

## Testing

- Oracles **computed** deterministically by `tests/validation/tier4_graph_traversal_demand_oracles.py`
  (exit 0); verbatim output preserved as an auditable receipt in the session log. Round-1
  LLM-confirmation verification anchored on the draft and missed two P1 oracle defects
  (GT-AFF-02 hub membership, GT-AFF-04 scope), which review caught and round 2 corrected.
- `ontos doctor`: 7 passed, 0 failed, 5 (pre-existing) warnings.
- `ontos map --sync-agents`: regenerated map + synced AGENTS.md; no new validation warnings
  on the artifacts.
- `git diff --check`: clean (no whitespace/conflict markers).
- Markdown links/anchors: all cross-doc links, the PRD `#fr-812…` anchor, and every
  intra-doc fragment resolve.
- Path/secret/runtime scan: no home-path leak, no secrets, no `folio/` or product-test changes.
