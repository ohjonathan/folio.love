---
id: folio-document-graph-operations-v1-7-0-B.1-codex-alignment
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.1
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

# Alignment review — folio-document-graph-operations-v1-7-0 / B.1 / alignment (assigned codex)

Alignment lens: does the Phase A spec conform to the approved product direction
(PR #89), the canonical Folio ontology relation directions, and the frozen
projection/trust/privacy boundaries in the manifest and reference docs?

## Contract-alignment check

| Approved contract | Aligned? | Evidence |
|---|---|---|
| Read-only projection; no graph/cache/index/sidecar written | yes | §5 builds in-memory only; matches manifest `G-scope-no-graph-artifact`. |
| Canonical relation directions consumed, not redefined | yes | §6 uses `Folio_Ontology_Architecture.md` directions; `depends_on`/`draws_from`/`supersedes`. |
| Active-engagement scope resolution | yes | §4 resolves scope before projection. |
| Cross-client privacy boundary preserved | partial | §6.2 emits edges to cross-client targets but does not clearly forbid computing posture/status on them. |
| Deterministic outputs (oracle-reproducible) | partial | Sort order and cycle normalization are under-pinned (see below). |

## Spec-conformance assessment

The spec is faithful to the approved direction and does not expand scope. The
alignment gaps are all determinism/authority questions: where two spec clauses
disagree, or where the spec leaves a canonical rule (sort, normalization, whole-
graph-invalid) implicit, an implementer could diverge from the frozen oracles
while still satisfying the prose.

## Issues found

### Blocking

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| AL-1 | **Candidate sort order unpinned (convergent with peer/adversarial/product).** No canonical key is stated; the oracle short-name display is being read as normative. | §7, §9.x | Pin to ascending full document id, bounded 50; oracle short names are illustrative only. |
| AL-2 | **`canonical_graph_invalid` trigger undefined vs `registry_corrupt` (convergent with peer).** The invalidation authority is ambiguous. | §5, error taxonomy | Define the trigger and separate whole-graph invalidation from recoverable per-edge diagnostics. |

### Should-fix

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| AL-3 | **Alternate path count "shortest" vs "all simple paths" contradiction (convergent).** §8/§9.3 and §9.2 disagree. | §8, §9.2, §9.3 | Adopt total = all eligible simple paths within depth; alternate = max(0, total − 1); no-path → 0/0/null. |
| AL-4 | **Supersedes-cycle normalization not specified (convergent with adversarial/product).** A rotation of the same cycle could be reported under different subjects. | §11 health finding | Normalize the cycle to its smallest full document id; the doctor finding's `subject_id` is that id. |
| AL-5 | **Depth unit not fixed.** | §8 | State depth is edges/hops, inclusive. |

## Verdict

**Request changes.** The spec aligns with the approved direction and preserves
the trust/privacy/read-only boundaries, but AL-1 and AL-2 must be pinned so the
implementation cannot drift from the canonical oracles, and AL-3–AL-5 should be
frozen alongside them. Warning-only provider-limited evidence; strict P3 not
certified.

## Notes

Static inspection of `phase_a_spec.md`, the manifest scope block, and the cited
ontology/direction references. Isolated Claude-family (claude-opus) session in
place of the route-blocked Codex alignment seat; cross-provider transmission was
not authorized (see `external_provider_blockage.md`). No strict-P3 claim.
