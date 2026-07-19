---
id: folio-document-graph-operations-v1-7-0-B.2-gemini-adversarial
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.2
role: adversarial
family: claude-opus
assigned_family: gemini
actual_family: claude-opus
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Gemini/Google) blocked by route profile; ran claude-opus"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [direct-run, static-inspection]
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Adversarial re-review — folio-document-graph-operations-v1-7-0 / B.2 / adversarial (assigned gemini)

Re-derivation of the B.1 attack surfaces against spec v1.1 (§13).

## Invariant re-derivation

The five invariants from B.1 (read-only; deterministic/oracle-reproducible;
one-node-one-reason counting; non-negative consistent path counts; single
canonical cycle representation) are re-checked against the revised prose.

## Attack-surface derivation

| Attack surface | Re-derived attack | Post-revision result |
|---|---|---|
| Cross-client status/posture leak | Request a query whose reachable edge points at a cross-client target. | Closed: §13.6 carves out cross-client targets — edge only, no posture/status. |
| Exclusion-reason double counting | Reach one node via `digest_node` and `digest_aggregation`. | Closed: §13.7 dedups by node id under a single highest-precedence reason (digest dominates flagged). |
| Negative alternate count | `total_path_count` = 0 or 1. | Closed: §13.2 clamps `alternate = max(0, total − 1)`. |
| Cycle-rotation nondeterminism | Enter a supersedes cycle at different rotations (illustrated by GT-XCUT-03: `pricing-b` vs `pricing-a`, 0204 < 0205). | Closed: §13.3 normalizes to the smallest full document id; subject is that id. |
| Candidate-order nondeterminism | Vary registry insertion order. | Closed: §13.1 pins ascending full document id. |

## Failure-mode analysis

The three B.1 blocking failure modes are no longer reachable in the prose: a
cross-client target yields no computed field, a doubly-reached node contributes
one count, and the alternate count cannot underflow. The two convergent
should-fixes (cycle normalization, candidate order) are pinned to canonical
keys.

## Issues found

### B.1 finding closure

| B.1 ID | Resolution | Verified |
|---|---|---|
| AD-1 cross-client leak | §13.6 | closed |
| AD-2 double count | §13.7 | closed |
| AD-3 negative alt count | §13.2 | closed |
| AD-4 cycle normalization | §13.3 | closed |
| AD-5 candidate order | §13.1 | closed |

### Blocking / Should-fix / Minor

None. No new attack surface was opened by the revision.

## Verdict

**Approve.** All B.1 adversarial findings, including the privacy-boundary
blocker, are closed in spec v1.1 §13. Warning-only provider-limited evidence;
this is NOT the assigned external-family adversarial review and does not certify
strict P3.

## Notes

Static inspection of spec v1.1 §13 against the B.1 adversarial artifact and the
frozen oracles (no implementation at B.2). Isolated Claude-family (claude-opus)
session for the route-blocked Gemini adversarial seat; no external transmission.
