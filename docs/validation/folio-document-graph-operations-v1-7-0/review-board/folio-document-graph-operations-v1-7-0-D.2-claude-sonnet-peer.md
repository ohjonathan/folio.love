---
id: folio-document-graph-operations-v1-7-0-D.2-claude-sonnet-peer
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.2
role: peer
family: claude-opus
assigned_family: claude-sonnet
actual_family: claude-opus
provider_limited_fallback: true
provider_limited_substitute: false
strict_p3_gap: "assigned Claude model not separately dispatched; ran claude-opus"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [direct-run, static-inspection]
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Peer review — folio-document-graph-operations-v1-7-0 / D.2 / peer (assigned claude-sonnet)

Implementation review of the Phase C tree (`folio/graph_scope.py`,
`folio/graph_projection.py`, `folio/graph_queries.py`, `folio/cli.py`) against
spec v1.1 and the 14 frozen oracles.

## Completeness check

The three commands are registered and the focused graph-query suites pass. The
projection is built once and queried read-only. One blocking correctness defect
was reproduced where a legitimate query endpoint is silently filtered as
transit, plus two human-output should-fix defects.

## Quality assessment

The `_transit_reasons` helper in `folio/graph_queries.py` centralizes the
exclusion vocabulary cleanly, and `build_projection` is a single deterministic
pass. The blocking defect is a boundary case in the transit filter: it does not
distinguish a node that is *traversed through* from a node that is the query's
own endpoint or a seed. The oracle explicitly guards this with `if t != b`
(only exclude when the transit node is not the endpoint), and the
implementation drops that guard.

## Issues found

### Blocking

| ID | Finding | Location | Reproduction | Suggested action |
|---|---|---|---|---|
| DP-1 | **Digest endpoint filtered as transit.** A digest node used as a *query endpoint* is wrongly excluded by the `digest_node` transit reason. `folio graph path X D` (D a digest) returns **no path**, and `folio graph affected D` returns a **null representative path**, even though D is the requested subject, not a transit hop. | `folio/graph_queries.py` `_transit_reasons` (digest_node / unscoped exclusion) | Build a projection where D is a digest reachable from X; `path X→D` yields no path and `affected D` yields null representative path. | `_transit_reasons` must exempt endpoints and seeds from the `digest_node` (and unscoped) exclusion, mirroring the flagged-transit exemption and the oracle's `if t != b`. Add a regression test. |

### Should-fix

| ID | Finding | Location | Suggested action |
|---|---|---|---|
| DP-2 | Human-readable footer reports a pre-truncation edge count, not the number actually emitted after truncation. | `folio/graph_queries.py` / CLI human formatter | Compute the footer from the real post-truncation emitted count. |
| DP-3 | `path`/`affected` override flags lack help text, so their effect is undiscoverable. | `folio/cli.py` | Add help text to the override flags. |

### Minor

None.

## Verdict

**Request changes.** DP-1 is a correctness blocker: a valid endpoint is
unreachable/nulled because the transit filter does not exempt endpoints and
seeds. DP-2 and DP-3 are honesty/discoverability should-fixes. Warning-only
provider-limited evidence; strict P3 not certified.

## Notes

Direct-run of the focused graph-query suites plus static inspection of
`_transit_reasons` and the CLI human formatter against the oracle's `if t != b`
guard. Isolated Claude-family (claude-opus) session for the assigned
claude-sonnet peer seat. No strict-P3 claim; no implementation file changed by
this reviewer.
