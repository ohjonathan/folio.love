---
id: folio-document-graph-operations-v1-7-0-D.2-gemini-adversarial
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.2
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

# Adversarial review — folio-document-graph-operations-v1-7-0 / D.2 / adversarial (assigned gemini)

Adversarial review of the Phase C implementation. Invariants were re-derived
from spec v1.1 and the oracles before any other seat's finding was consulted.

## Invariant re-derivation

1. An excluded node is counted exactly once, under a single highest-precedence
   reason; aggregate counts never exceed the node population.
2. Any structurally malformed canonical input yields a structured error
   envelope, never an unhandled exception.
3. The read-only projection tolerates a corrupt registry row without crashing.

## Attack-surface derivation

| Attack surface | Derived attack | Result |
|---|---|---|
| Multi-relation double count | Reach one node via `depends_on` (as `digest_node`) **and** `draws_from` (as `digest_aggregation`); inspect `affected` `excluded_by_reason`. | **Defect DX-1**: the node is counted once per reason, inflating the aggregate. |
| Corrupt registry row | Feed a deck row missing required `RegistryEntry` fields and run any query. | **Defect DX-2**: raises `TypeError` (unhandled crash) instead of a structured error. |
| In-scope supersedes cycle disclosure | Query a path/affected that crosses an in-scope supersedes cycle. | Should-fix DX-3: human output does not disclose the cycle. |

## Failure-mode analysis

- **DX-1** corrupts `affected` aggregates: `excluded_by_reason` is keyed by
  reason, so a node reached through two relation classes is added twice. The
  human summary then reports more excluded nodes than exist — a lying aggregate.
- **DX-2** is a robustness/availability failure: a single malformed deck row
  crashes the command with a raw `TypeError` and no envelope, so a corrupt
  canonical input takes down the whole read-only query instead of degrading to
  a diagnostic.

## Issues found

### Blocking

| ID | Finding | Location | Reproduction | Suggested action |
|---|---|---|---|---|
| DX-1 | **`affected` aggregation double counts.** `excluded_by_reason` keyed by reason double-counts one node reached via `depends_on` (digest_node) and `draws_from` (digest_aggregation). | `folio/graph_queries.py` affected aggregation | Construct a node reachable by both relations; `affected` reports it under two reason buckets. | Dedup by node id under a single highest-precedence reason. Add a regression test. |
| DX-2 | **Corrupt registry row crashes with no envelope.** A deck row missing required `RegistryEntry` fields raises `TypeError` instead of a structured error. | `folio/graph_queries.py` `_prepare` / `folio/graph_projection.py` `build_projection` | Remove a required field from a deck row; run any graph query → `TypeError`. | Add a `_prepare` structural pre-check plus a `build_projection` guard that returns `canonical_graph_invalid`. Add a regression test. |

### Should-fix

| ID | Finding | Location | Suggested action |
|---|---|---|---|
| DX-3 | Human `path`/`affected` output does not disclose in-scope supersedes cycles the traversal crossed. | CLI human formatter | Disclose in-scope supersedes cycles in the human output. |

### Minor

None.

## Verdict

**Request changes.** DX-1 (lying aggregate) and DX-2 (unhandled crash on corrupt
canonical input) are genuine blockers; DX-3 is a disclosure should-fix.
Warning-only provider-limited evidence; this is NOT the assigned external-family
adversarial review and does not certify strict P3.

## Notes

Direct-run of adversarial repros against the Phase C tree plus static
inspection of the aggregation and `_prepare`/`build_projection` paths. Isolated
Claude-family (claude-opus) session for the route-blocked Gemini adversarial
seat; no external transmission. No implementation file changed by this reviewer.
