---
id: folio-document-graph-operations-v1-7-0-B.1-claude-sonnet-ux-product
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.1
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

# Product review — folio-document-graph-operations-v1-7-0 / B.1 / product (assigned claude-sonnet-ux)

Product/UX lens on the Phase A spec. The product direction is frozen (PR #89)
and was not reopened; this review evaluates whether the described user
experience is coherent, honest, and understandable, not whether the feature
should exist.

## User-value assessment

The three commands answer real questions a consultant asks: "what does this
document explain / draw from?" (`explain`), "how are these two connected?"
(`path`), and "what is downstream if this changes?" (`affected`). The read-only,
no-artifact contract is the right default for a trust-sensitive corpus. The
supersedes-cycle doctor finding surfaces a real data-hygiene problem. Value is
clear; the friction is in output determinism and disclosure.

## UX-friction inventory

| Friction | Where | Impact |
|---|---|---|
| Candidate lists appear in an unpredictable order | refusal/suggestion output | A user re-running the same query could see candidates reorder, eroding trust in a "read-only, deterministic" tool. |
| `--relation` accepted values not enumerated in help/spec | command flags | A user cannot discover which relations are filterable without reading source. |
| "shortest path" language vs all-paths counting | `path` output | The count label would mislead a user about what the number means. |
| Depth unit unstated | `path`/`affected` | A user cannot predict whether `--depth 2` means two hops or two node levels. |

## Failure-visibility

Refusals and exclusions are surfaced to the user, which is good. But the
supersedes-cycle case and the cross-client carve-out need the *human* output to
say plainly why something was withheld or flagged, or the user will read a
truncated/refused result as a bug rather than a boundary.

## Issues found

### Should-fix

| ID | Finding | Suggested resolution |
|---|---|---|
| PX-1 | Candidate ordering must be deterministic and documented (convergent with peer/alignment/adversarial). | Ascending full document id, bounded 50; note oracle short names are display-only. |
| PX-2 | `--relation` accepted values must be enumerated (convergent with peer). | Pin and document the choice set; show it in help text. |
| PX-3 | Path-count label must match what is counted. | Drop "shortest"; label total vs alternate consistently. |

### Minor

| ID | Finding | Suggested resolution |
|---|---|---|
| PX-4 | Depth unit should be stated for users. | Say depth is hops, inclusive. |

## Verdict

**Request changes.** No product-direction objection. The should-fix items are
UX-honesty defects: an unpredictable candidate order, an undiscoverable
`--relation` set, and a misleading path-count label would each make a
deterministic read-only tool feel untrustworthy. Warning-only provider-limited
evidence; strict P3 not certified.

## Notes

Static inspection of `phase_a_spec.md` command/output sections and the frozen
oracle display forms. Isolated Claude-family (claude-opus) session standing in
for the assigned claude-sonnet-ux product seat under the provider-limited
fallback contract. No strict-P3 claim.
