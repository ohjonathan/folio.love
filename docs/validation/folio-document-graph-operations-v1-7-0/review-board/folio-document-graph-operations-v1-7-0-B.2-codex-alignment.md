---
id: folio-document-graph-operations-v1-7-0-B.2-codex-alignment
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.2
role: alignment
family: claude-opus
assigned_family: codex
actual_family: claude-opus
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Codex/OpenAI) blocked by route profile; ran claude-opus"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [direct-run, static-inspection]
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Alignment re-review — folio-document-graph-operations-v1-7-0 / B.2 / alignment (assigned codex)

Re-review of spec v1.1 (§13) against the B.1 alignment findings and the approved
direction/boundaries.

## Contract-alignment check

| Contract | Aligned after v1.1? | Evidence |
|---|---|---|
| Deterministic candidate ordering | yes | §13.1 pins ascending full document id, bound 50. |
| Whole-graph invalid authority | yes | §13.5 separates `canonical_graph_invalid` from `registry_corrupt` and per-edge diagnostics. |
| Path-count consistency | yes | §13.2 unifies §8/§9.2/§9.3 on all-simple-paths counting. |
| Cross-client privacy carve-out | yes | §13.6 removes posture/status on cross-client targets. |
| Cycle normalization | yes | §13.3 normalizes to smallest full document id. |

## Spec-conformance assessment

The revision keeps the spec inside the approved scope and strengthens its
alignment to the canonical ontology and the read-only/privacy boundaries. Every
alignment gap I raised at B.1 is now pinned to a canonical rule that the 14
oracles can enforce.

## Issues found

### B.1 finding closure

| B.1 ID | Resolution | Verified |
|---|---|---|
| AL-1 candidate sort | §13.1 | closed |
| AL-2 `canonical_graph_invalid` | §13.5 | closed |
| AL-3 alternate path count | §13.2 | closed |
| AL-4 cycle normalization | §13.3 | closed |
| AL-5 depth unit | §13.4 | closed |

### Blocking / Should-fix / Minor

None.

## Verdict

**Approve.** Spec v1.1 conforms to the approved direction and closes every B.1
alignment finding without scope drift. Warning-only provider-limited evidence;
strict P3 not certified.

## Notes

Static inspection of spec v1.1 §13 and the manifest scope block. Isolated
Claude-family (claude-opus) session for the route-blocked Codex alignment seat;
no content transmitted externally. No strict-P3 claim.
