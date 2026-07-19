---
id: folio-document-graph-operations-v1-7-0-B.3-canonical-verdict
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.3
role: meta-consolidator
family: claude-opus
status: completed
verdict: approve_for_implementation
provider_limited_fallback: true
canonical_p3_evidence: false
strict_p3_certified: false
families_consulted: [claude-sonnet, claude-sonnet-ux]
verdicts_consulted:
  - review-board/folio-document-graph-operations-v1-7-0-B.1-claude-sonnet-peer.md
  - review-board/folio-document-graph-operations-v1-7-0-B.1-codex-alignment.md
  - review-board/folio-document-graph-operations-v1-7-0-B.1-gemini-adversarial.md
  - review-board/folio-document-graph-operations-v1-7-0-B.1-claude-sonnet-ux-product.md
  - review-board/folio-document-graph-operations-v1-7-0-B.2-claude-sonnet-peer.md
  - review-board/folio-document-graph-operations-v1-7-0-B.2-codex-alignment.md
  - review-board/folio-document-graph-operations-v1-7-0-B.2-gemini-adversarial.md
  - review-board/folio-document-graph-operations-v1-7-0-B.2-claude-sonnet-ux-product.md
consolidation_mode: external
preserved_blocker_ids: []
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3
> evidence). External-provider review diversity (Codex/OpenAI, Gemini/Google)
> was harness-blocked; independent Claude-family sessions performed the
> alignment and adversarial lenses as documented substitutes. Strict P3 is not
> certified. The draft PR remains subject to maintainer review.

# B.3 canonical design verdict — folio-document-graph-operations-v1-7-0

## Context

Consolidates the B.1 four-seat design review (peer, alignment, adversarial,
product) and the B.2 re-review of the corrected spec (v1.1). The product
direction is frozen (PR #89) and was not reopened. All four B.1 seats returned
"Request changes" with convergent, genuine findings; all were correctness or
determinism defects in the spec's prose, not scope challenges.

## Family verdict table

| Round | Seat (assigned → actual) | Verdict (B.1 → B.2) |
|---|---|---|
| Design | peer (claude-sonnet) | Request changes → Approve |
| Design | alignment (codex → claude-sonnet) | Request changes → Approve |
| Design | adversarial (gemini → claude-sonnet) | Request changes → Approve |
| Design | product (claude-sonnet-ux) | Request changes → Approve |

## Preserved blockers

None. Every B.1 blocking and convergent should-fix finding was resolved in spec
v1.1 §13 (see below) and re-reviewed clean at B.2.

## Downgraded blockers

None.

## Convergent findings resolved in spec v1.1 (§13)

1. **Candidate sort key (all four seats).** Refusal candidate lists are now
   pinned to ascending full document id (bounded to 50); the oracle's short-name
   display is documented as illustrative. (§13.1)
2. **Alternate path count (three seats).** `total_path_count` counts all
   eligible simple paths within depth; `alternate_path_count = max(0, total −
   1)`; the "shortest" wording was removed from §8/§9.3; no-path → 0/0/null.
   (§13.2)
3. **Supersedes-cycle normalization (three seats).** Rotation normalized to the
   smallest full document id; the doctor finding's `subject_id` is that id.
   (§13.3)
4. **Depth unit (two seats).** Depth is edges/hops, inclusive. (§13.4)
5. **`canonical_graph_invalid` trigger (peer, alignment).** Defined vs
   `registry_corrupt` vs recoverable per-edge diagnostics. (§13.5)
6. **Cross-client edge fields / status leak (adversarial).** §6.2 carved out
   cross-client targets: no posture/status computed. (§13.6)
7. **Exclusion-reason precedence / double counting (adversarial).** Single
   highest-precedence reason per excluded node; digest dominates flagged. (§13.7)
8. **`--relation` accepted values + bound enforcement (peer, product).** Choice
   set pinned; out-of-range bounds reject at exit 2. (§13.8)
9. **`review_flags` node field (peer).** Added to §6.1. (§13.9)

## Should-fix findings

All should-fix items (truncation-footer mapping, scope_required overloading,
candidate format/bound, confirmation-metadata timestamp exclusion,
same-client cross-engagement disclosure clarity) are addressed in spec v1.1
§13 and the command/error sections.

## Contradictions

The only cross-seat tension was display-form (oracle short names vs product
full ids); resolved in favor of deterministic full-id encoding with the oracle
short names documented as illustrative. No unresolved contradiction remains.

## Metrics

- B.1 seats: 4 (1 peer + 1 alignment + 1 adversarial + 1 product).
- Blocking findings raised: candidate-sort (×4 convergent), alternate-count
  (×3), supersedes-normalization (×3), cross-client-status-leak (×1),
  exclusion-precedence (×1), alt-count-negative (×1). All resolved.
- Preserved blockers after B.2: 0.

## Required actions for author

Completed: spec advanced to v1.1 with §13 consolidation; implementation follows
the pinned rules and reproduces all 14 frozen oracles.

## Verdict

**Approve for implementation.** No preserved canonical blockers. Provider-limited
warning-only evidence; strict P3 is false; maintainer PR review remains the gate.
