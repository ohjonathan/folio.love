---
id: log_20260717_review-pr-89-claude-fable-feedback
type: log
status: complete
event_type: exploration
source: codex
branch: codex/graphify-lessons-report
created: '2026-07-17'
concepts:
  - graph_projection
  - graph_query
  - review_feedback
  - roadmap_alignment
  - trust_governance
---

# Review PR #89 Claude Fable Feedback

## Goal

Review Claude Fable's top-level feedback on draft PR #89, verify the material
claims against Folio's PRD, roadmap, runtime, and proposal contracts, and define
a bounded revision scope before editing the report.

## Key Decisions

- Treat the phase/gate contradictions as required corrections: P0 currently
  requires incremental machinery and structured evidence that no P0 step builds.
- Standardize the pilot on `explain`, directed `path`, and bounded,
  relation-aware `affected`; keep corpus search under FR-806 and defer proposal
  overlays until the parent proposal contract is explicitly revised.
- Add explicit reconciliation with FR-805, FR-806, FR-808, and F-406, including
  a demonstrated-need artifact before implementation.
- Define canonical edge classes and command-specific behavior for flagged
  digests, audited confirmed relations, and human-authored relations rather than
  applying proposal-layer trust rules indiscriminately.
- Add P0 hub suppression, bounded `affected`, active-engagement resolution,
  cycle handling, and build-cost measurement; retain change-set impact and
  portability/freshness as high-value follow-ons.
- Correct the CLI/MCP parity statement and ground privacy, installer, merge,
  retry, and issue-history claims more precisely.
- Do not copy the full capability scoring table into the report. Preserve
  `folio ready` and lineage/defensibility as concise future value hypotheses,
  subject to separate product validation.

## Alternatives Considered

- Apply every suggestion in the 23-agent review: rejected because the report
  would become an unreviewed product roadmap and blur source-backed lessons with
  speculative capability ideation.
- Make only citation fixes: rejected because the internal phase/gate
  contradictions and PRD conflicts are substantive.
- Begin implementation immediately: rejected because the prioritization matrix
  requires demonstrated real-query need before custom traversal investment and
  the user asked first for review of the feedback.

## Impacts

- No report, code, PR comment, or GitHub thread was changed in this review turn.
- A recommended revision package is ready for user confirmation.
- The existing model-policy checkout and its untracked logs remain untouched.

## Testing

- `ontos activate`: usable with warnings; no validation errors.
- `scripts/llm-dev doctor`: PASS.
- Verified FR-805, FR-806, FR-808, F-406, digest flagged-edge behavior, current
  library-wide scope semantics, entity storage gaps, and shared envelope/evidence
  typing against the PR branch.
- Fetched the linked top-level PR comment through the GitHub connector and
  confirmed it is not an inline review thread.

## Next Step

Await user confirmation of the bounded revision package before editing, pushing,
or replying on GitHub.
