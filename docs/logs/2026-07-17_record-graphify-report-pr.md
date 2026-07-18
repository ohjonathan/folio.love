---
id: log_20260717_record-graphify-report-pr
type: log
status: complete
event_type: address-pr-89-graphify-review-feedback
source: codex
branch: codex/graphify-lessons-report
created: 2026-07-17
concepts:
  - graph_projection
  - review_feedback
  - roadmap_alignment
  - trust_governance
  - github_pr
---

# Address PR #89 Graphify Review Feedback

## Goal

Apply the user-approved revision package from Claude Fable's review of draft PR
#89, verify each material correction against the pinned Graphify source and
Folio's current requirements, and update the existing PR without changing
runtime behavior or replying to the review comment.

## Key Decisions

- Put a 10–15-scenario demonstrated-demand gate before implementation.
- Narrow P0 to a clean, in-memory, document-only directed projection with
  `explain`, directed `path`, and bounded relation-aware `affected`.
- Keep `folio graph query`, proposal overlays, entity traversal, and persistent
  incremental state outside P0.
- Reconcile the recommendation explicitly with FR-805, FR-806, FR-808, F-406,
  and the Tier 4 proposal contract.
- Make active-engagement resolution, canonical edge classes, trust behavior,
  hub suppression, output bounds, cycle handling, and ambiguity refusal part of
  the command contract.
- Treat structured proposal evidence as a breaking parent-contract revision,
  not a graph-local P0 change.
- Keep `folio ready`, lineage, and change impact as concise product hypotheses
  requiring separate validation.

## Alternatives Considered

- Keep the original four-command pilot: rejected because `folio graph query`
  overlaps FR-806 and conflates deterministic traversal with discovery search.
- Add proposal overlay support immediately: rejected because current
  `signals` and `evidence_bundle` fields are string lists and the parent proposal
  contract has not approved a structured-evidence migration.
- Persist and incrementally update the projection in P0: deferred until clean
  build latency demonstrates a real need for state.
- Claim FR-805 completion with document traversal: rejected because the
  document-to-entity relationship contract is unresolved.

## Impacts

- Revises `docs/reports/graphify_lessons_for_folio.md` and its Ontos dependency
  metadata.
- Corrects the original session-log heading and scalar formatting.
- Adds review and implementation session records and refreshes Ontos-managed
  context metadata.
- Changes no Folio runtime code, configuration, schema, tests, or validation
  artifacts.
- Leaves the user's separate model-policy checkout and untracked files
  untouched.

## Testing

- Pinned Graphify checkout verified at
  `cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780`; current issue state for #1948
  rechecked through GitHub before correcting the report.
- `scripts/llm-dev doctor`: PASS in the primary repository checkout. The
  isolated PR worktree cannot run the wrapper because its local
  `.llm-dev/framework` checkout is intentionally absent.
- Local Markdown files: 16 checked, 0 missing.
- Local Markdown anchors: 16 checked, 0 missing.
- `ontos map --sync-agents`: 488 documents; AGENTS metadata refreshed.
- `ontos doctor`: 9 checks passed, 0 failed, 3 repository-level warnings.
- `git diff --check`: PASS.
- Upstream Graphify tests were not rerun because this remains a documentation-
  only assessment, not an integration.
- No Tier validation artifacts were created because this work is not a Tier 1,
  Tier 2, or other validation run.

## Publishing

- Branch: `codex/graphify-lessons-report`
- Draft PR: [#89](https://github.com/ohjonathan/folio.love/pull/89)
- The review comment was not replied to or resolved; the user authorized the
  report revision, not review-thread mutation.
