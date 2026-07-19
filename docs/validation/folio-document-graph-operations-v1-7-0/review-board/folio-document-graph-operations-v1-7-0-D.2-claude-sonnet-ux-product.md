---
id: folio-document-graph-operations-v1-7-0-D.2-claude-sonnet-ux-product
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.2
role: product
family: claude-opus
assigned_family: claude-sonnet-ux
actual_family: claude-opus
provider_limited_fallback: true
provider_limited_substitute: false
strict_p3_gap: "assigned Claude model not separately dispatched; ran claude-opus"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [direct-run, static-inspection]
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Product review — folio-document-graph-operations-v1-7-0 / D.2 / product (assigned claude-sonnet-ux)

Product/UX lens on the Phase C human-readable output for `explain`, `path`, and
`affected`.

## User-value assessment

The commands deliver the intended value and the JSON envelopes match the
oracles. The friction is entirely in the human-readable surface: the counts and
disclosures a user reads must be true and discoverable, and three of them are
not yet.

## UX-friction inventory

| Friction | Where | Impact |
|---|---|---|
| Footer edge count is pre-truncation, not what was emitted | human formatter footer | A user sees "N edges" but the display shows fewer; the summary contradicts the body. |
| Override flags on `path`/`affected` have no help text | CLI `--help` | A user cannot discover what the override flags do without reading source. |
| In-scope supersedes cycles are not disclosed in human output | `path`/`affected` human output | A user crossing a superseded chain sees a result with no explanation of the cycle, and may read it as a bug. |

## Failure-visibility

Refusals and exclusions are visible, but the truncation footer actively
misreports the emitted count, and a crossed supersedes cycle is invisible in the
human view. Both make correct behavior look wrong.

## Issues found

### Should-fix

| ID | Finding | Suggested action |
|---|---|---|
| PXD-1 | Human footer must report the real post-truncation emitted count. | Compute the footer from the emitted set. |
| PXD-2 | `path`/`affected` override flags need help text. | Add help text to the override flags. |
| PXD-3 | Human `path`/`affected` must disclose in-scope supersedes cycles. | Surface the in-scope cycle in the human output. |

### Minor

None.

## Verdict

**Request changes.** No product-direction objection and no data-correctness
blocker from this lens, but PXD-1–PXD-3 are UX-honesty defects: a footer that
misreports the emitted count, undiscoverable override flags, and an undisclosed
supersedes cycle each make a correct, deterministic tool feel untrustworthy.
Warning-only provider-limited evidence; strict P3 not certified.

## Notes

Direct-run of the CLI human formatter for the three commands plus static
inspection of the footer/count and help-text code paths. Isolated Claude-family
(claude-opus) session for the assigned claude-sonnet-ux product seat. No
strict-P3 claim; no implementation file changed by this reviewer.
