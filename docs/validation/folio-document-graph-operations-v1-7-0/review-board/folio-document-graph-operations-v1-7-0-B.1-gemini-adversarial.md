---
id: folio-document-graph-operations-v1-7-0-B.1-gemini-adversarial
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.1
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

# Adversarial review — folio-document-graph-operations-v1-7-0 / B.1 / adversarial (assigned gemini)

Adversarial design review of `phase_a_spec.md`. Invariants were re-derived from
the approved direction and the 14 frozen oracles before any other seat's finding
was consulted.

## Invariant re-derivation

1. The projection is read-only: no query may compute or leak state for a
   cross-client target document.
2. Every output is deterministic and reproduces the frozen oracle for the same
   input state — including ordering, counts, and health-finding subjects.
3. An excluded node is counted exactly once, under a single reason; aggregate
   counts never exceed the node population.
4. Path and alternate-path counts are non-negative and internally consistent
   with the enumerated paths.
5. A supersedes cycle has one canonical representation regardless of which
   rotation the traversal encountered first.

## Attack-surface derivation

| Attack surface | In scope? | Derived attack | Result |
|---|---|---|---|
| Cross-client status/posture leak | yes | Request `affected`/`explain` where a reachable edge points at a cross-client document; does the spec compute posture/status on it? | **Defect AD-1**: §6.2 emits the edge but does not forbid computing target status → leak. |
| Exclusion-reason double counting | yes | Reach one node via two relations (e.g. `depends_on` as `digest_node` and `draws_from` as `digest_aggregation`); is it counted twice? | **Defect AD-2**: reason-keyed aggregation double counts. |
| Negative / inconsistent alternate count | yes | No path exists, or exactly one path exists; what does alternate count report? | **Defect AD-3**: alternate count may go negative (1 − 2) without a clamp. |
| Cycle-rotation nondeterminism | yes | Feed a supersedes cycle entered at different rotations; is the reported subject stable? | **Defect AD-4** (convergent): no normalization → unstable subject. |
| Candidate ordering nondeterminism | yes | Two endpoints with different registry insertion order; does candidate order change? | **Defect AD-5** (convergent): sort key unpinned. |

## Failure-mode analysis

- **AD-1 cross-client leak** is the highest-severity failure: a query on an
  in-scope document could disclose the posture, status, title, or tags of a
  document belonging to a different client. The spec must carve cross-client
  targets out of any computed field, emitting only the bare (redacted) edge.
- **AD-2 double count** corrupts `affected` aggregates: the same node reached by
  two relation classes inflates `excluded_by_reason` totals beyond the true node
  count, so the human-readable summary lies about impact size.
- **AD-3 negative alternate count** is a contract violation whenever
  `total_path_count` is 0 or 1; a naive `total − 1` underflows to −1.

## Issues found

### Blocking

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| AD-1 | Cross-client status/posture leak: §6.2 emits edges to cross-client targets without forbidding computed status/posture. | §6.2 | Carve out cross-client targets — emit the edge only; compute no posture/status/title/tags. |
| AD-2 | Exclusion-reason double counting when a node is reached via two relation classes. | §9 affected aggregation | Dedup by node id under a single highest-precedence reason (digest dominates flagged). |
| AD-3 | Alternate path count can go negative. | §8, §9.2 | `alternate_path_count = max(0, total − 1)`; clamp at 0. |

### Should-fix

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| AD-4 | Supersedes-cycle normalization unspecified (convergent). | §11 | Normalize to smallest full document id; that id is the doctor finding subject. |
| AD-5 | Candidate sort order unpinned (convergent). | §7, §9.x | Ascending full document id, bounded 50. |

## Verdict

**Request changes.** AD-1 is a privacy-boundary defect and must be closed before
implementation; AD-2 and AD-3 are determinism/consistency defects that would
otherwise ship a lying aggregate and an underflowing count. AD-4 and AD-5
converge with the other lenses. Warning-only provider-limited evidence; this is
NOT the assigned external-family adversarial review and does not certify strict
P3.

## Notes

Static inspection plus manual re-derivation against the 14 frozen oracles (no
implementation exists at B.1). Isolated Claude-family (claude-opus) session
standing in for the route-blocked Gemini adversarial seat; no repository content
was transmitted to any external provider (see `external_provider_blockage.md`).
