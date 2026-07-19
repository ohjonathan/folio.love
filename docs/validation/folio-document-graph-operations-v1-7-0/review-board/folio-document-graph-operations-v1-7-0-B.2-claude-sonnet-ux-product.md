---
id: folio-document-graph-operations-v1-7-0-B.2-claude-sonnet-ux-product
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.2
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

# Product re-review — folio-document-graph-operations-v1-7-0 / B.2 / product (assigned claude-sonnet-ux)

Re-review of spec v1.1 (§13) against the B.1 product findings.

## User-value assessment

The corrected spec preserves the user value of the three commands and the
doctor finding while removing the UX-honesty risks the B.1 product lens raised.
The read-only, deterministic story is now internally consistent.

## UX-friction inventory

| B.1 friction | Resolution in v1.1 | Status |
|---|---|---|
| Unpredictable candidate order | §13.1 pins ascending full document id; display short names documented as illustrative. | resolved |
| Undiscoverable `--relation` set | §13.8 pins the choice set (surfaced in help). | resolved |
| Misleading "shortest" path label | §13.2 relabels total vs alternate consistently. | resolved |
| Depth unit unstated | §13.4 states hops, inclusive. | resolved |

## Failure-visibility

The revision keeps refusals, exclusions, and the cross-client carve-out visible
in output, and the display-form tension (oracle short names vs full ids) is
resolved in favor of deterministic full-id encoding with the short names
documented as illustrative — the one cross-seat tension noted at B.1.

## Issues found

### B.1 finding closure

| B.1 ID | Resolution | Verified |
|---|---|---|
| PX-1 candidate order | §13.1 | closed |
| PX-2 `--relation` set | §13.8 | closed |
| PX-3 path-count label | §13.2 | closed |
| PX-4 depth unit | §13.4 | closed |

### Should-fix / Minor

None.

## Verdict

**Approve.** Every B.1 product friction is resolved in spec v1.1 §13; the
deterministic read-only experience is now coherent and honestly labeled.
Warning-only provider-limited evidence; strict P3 not certified.

## Notes

Static inspection of spec v1.1 §13 command/output sections. Isolated
Claude-family (claude-opus) session for the assigned claude-sonnet-ux product
seat. No strict-P3 claim.
