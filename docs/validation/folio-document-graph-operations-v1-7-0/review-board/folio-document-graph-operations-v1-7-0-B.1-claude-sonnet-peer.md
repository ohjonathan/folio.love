---
id: folio-document-graph-operations-v1-7-0-B.1-claude-sonnet-peer
deliverable_id: folio-document-graph-operations-v1-7-0
phase: B.1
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

# Peer review — folio-document-graph-operations-v1-7-0 / B.1 / peer (assigned claude-sonnet)

Design review of the Phase A specification (`phase_a_spec.md`) for the v1.7.0
read-only document-graph query slice: scope resolution, in-memory projection,
`folio graph explain`, `folio graph path`, `folio graph affected`, and the
supersedes-cycle health finding.

## Completeness check

The spec covers the full requested command surface, the projection boundary
(no persisted graph/cache/index/sidecar), the canonical relation directions,
and the cross-client privacy carve-out. It reproduces all 14 frozen Tier-4
scenario oracles as acceptance targets. Three determinism gaps remain that
would force an implementer to invent behavior the oracles do not pin, and one
node field is referenced without being defined.

## Quality assessment

The central abstraction — one immutable directed multi-edge projection built
once per invocation, then queried by explain/path/affected — is sound and maps
cleanly to the read-only contract. The refusal and exclusion vocabulary is
mostly complete. The weaknesses are precision defects in prose, not scope or
architecture problems: sort order, path counting, cycle normalization, and the
`canonical_graph_invalid` trigger are each described in a way that admits more
than one conforming implementation.

## Issues found

### Blocking

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| PR-1 | **Candidate sort order is unpinned.** Refusal candidate lists (e.g. out-of-scope endpoint suggestions) are called "sorted candidates" but no key is defined; the oracle displays short names, which reads as if the display form were normative. Two conforming implementations could emit different candidate orderings and both pass the prose. | §7 refusal envelope; §9.x candidate lists | Pin candidates to ascending **full document id**, bound the list (50), and document the oracle short-names as illustrative display only. |
| PR-2 | **`canonical_graph_invalid` trigger is undefined vs `registry_corrupt` and vs recoverable per-edge diagnostics.** The spec names the state but does not say what raises it, so an implementer cannot tell a corrupt registry from a single malformed edge. | §5 projection build; error taxonomy | Define `canonical_graph_invalid` precisely, separate it from `registry_corrupt`, and specify which conditions are recoverable per-edge diagnostics vs whole-graph invalidation. |

### Should-fix

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| PR-3 | **Alternate path count wording is inconsistent.** §8/§9.3 say "shortest" while §9.2 counts all simple paths within depth. The two cannot both be authoritative. | §8, §9.2, §9.3 | Remove "shortest"; define `total_path_count` = all eligible simple paths within depth and `alternate_path_count = max(0, total − 1)`; no-path → 0/0/null. |
| PR-4 | **`--relation` accepted values and bound enforcement are not frozen.** The choice set for `--relation` and the rejection behavior for out-of-range depth/bound values are unspecified. | §9 command flags | Pin the `--relation` choice set; reject out-of-range bounds at exit 2. |
| PR-5 | **`review_flags` node field is used but not defined in §6.1.** Node output references review flags without a schema entry. | §6.1 node fields | Add `review_flags` to the §6.1 node field list. |

### Minor

| ID | Finding | Location | Suggested resolution |
|---|---|---|---|
| PR-6 | **Depth unit ambiguity.** "Depth" is not stated as edges/hops vs node levels. | §8 | State depth is edges/hops, inclusive. |

## Verdict

**Request changes.** PR-1 and PR-2 must be resolved before implementation because
they leave the candidate ordering and the whole-graph-invalid trigger
non-deterministic; PR-3 through PR-6 should be frozen in the same revision so
Phase C does not invent path-count, flag-choice, or node-schema behavior. This
is warning-only provider-limited evidence and does not certify strict P3.

## Notes

Static inspection of the Phase A spec plus a direct read-through of the 14
frozen oracle scenarios; no implementation exists yet at B.1, so no tests were
run. Isolated Claude-family (claude-opus) session standing in for the assigned
claude-sonnet peer seat under the documented provider-limited fallback contract.
No external-family or strict-P3 claim is made.
