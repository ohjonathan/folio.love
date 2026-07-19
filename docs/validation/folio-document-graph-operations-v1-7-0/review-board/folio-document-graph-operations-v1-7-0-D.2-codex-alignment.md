---
id: folio-document-graph-operations-v1-7-0-D.2-codex-alignment
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.2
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

# Alignment review — folio-document-graph-operations-v1-7-0 / D.2 / alignment (assigned codex)

Alignment lens on the Phase C implementation: does it conform to spec v1.1, the
canonical scope-classification authority, and the cross-client privacy boundary?

## Contract-alignment check

| Contract | Aligned? | Evidence |
|---|---|---|
| Scope classification uses the authoritative source | **no** | `build_projection` classifies client/engagement from the **registry**, which can be stale; the spec's privacy boundary requires the document's own frontmatter to be authoritative. |
| Cross-client targets are redacted | partial | Redaction keys off registry classification only; a stale registry can misclassify a cross-client doc as in-scope. |
| Read-only / no artifact | yes | No graph/cache/index/sidecar written. |
| Deterministic outputs | yes | Ordering and counts match the oracles after the peer/adversarial fixes land. |

## Spec-conformance assessment

The implementation follows spec v1.1 for the query surface, but the
scope-classification authority is wrong in a way that has a privacy
consequence. Because classification reads the registry rather than the
document's frontmatter, a registry that is stale relative to a moved/reclassified
document can label a cross-client document as in-scope and then emit its title,
tags, and path instead of a redacted stub.

## Issues found

### Blocking

| ID | Finding | Location | Reproduction | Suggested action |
|---|---|---|---|---|
| DA-1 | **Client/engagement not read from frontmatter (authoritative).** Scope classification uses registry client/engagement; a stale registry misclassifies a cross-client document as in-scope and leaks its title/tags/path. | `folio/graph_projection.py` `build_projection` | Register a document under client A but set its frontmatter to client B; query it in scope A — the projection emits full B fields instead of a redacted stub. | `build_projection` must read client/engagement from **frontmatter** (authoritative) and redact to a stub if the target is cross-client by **either** registry **or** frontmatter. Add a regression test. |

### Should-fix

| ID | Finding | Location | Suggested action |
|---|---|---|---|
| DA-2 | `explain` exclusions are computed over a post-truncation edge subset and are not deduped by node, so the exclusion list can be incomplete/repetitive. | `folio/graph_queries.py` explain path | Compute exclusions over the full pre-truncation edge set and dedup by node. |

### Minor

None.

## Verdict

**Request changes.** DA-1 is a privacy-alignment blocker: the wrong
classification authority can leak cross-client fields. DA-2 is a completeness
should-fix on the exclusion set. Warning-only provider-limited evidence; strict
P3 not certified.

## Notes

Direct-run of the projection/scope unit suite plus static inspection of
`build_projection`'s classification source. Isolated Claude-family
(claude-opus) session for the route-blocked Codex alignment seat; no repository
content transmitted externally (see `external_provider_blockage.md`). No
implementation file changed by this reviewer.
