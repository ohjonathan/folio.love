---
id: folio-document-graph-operations-v1-7-0-D.1-local-review
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.1
role: local-review
family: claude-opus
status: completed
review_basis: current_manifest_scoped_worktree
provider_limited_fallback: true
canonical_p3_evidence: false
strict_p3_certified: false
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# D.1 local implementation review

## Outcome

Approve for the warning-only D.2 review board. The Phase C implementation
matches the approved spec v1.1 (§13) contracts, remains inside the v1.7.0
manifest scope, writes no graph/cache/index/sidecar artifact, and reproduces
the 14 frozen Tier-4 oracle scenarios. This local pass does not replace the
external-family evidence required for strict P3, and — as recorded below — it
did not find every boundary defect the D.2 lenses later found.

## Reviewed surfaces

- Active-engagement scope resolution (`folio/graph_scope.py`).
- In-memory directed multi-edge projection (`folio/graph_projection.py`).
- `folio graph explain`, `folio graph path`, `folio graph affected`
  (`folio/graph_queries.py`, `folio/cli.py`).
- Deterministic supersedes-cycle health finding.
- Read-only boundary: no persisted graph artifact.

## Contract checks

| Normative requirement (spec v1.1) | Result | Evidence |
|---|---|---|
| Active-engagement scope resolved before projection | covered | `graph_scope` resolves scope; projection consumes it. |
| Read-only in-memory projection; no graph/cache/index/sidecar written | covered | `build_projection` returns an in-memory object; no writer path; `G-scope-no-graph-artifact` holds. |
| Canonical relation directions consumed, not redefined (§6) | covered | `depends_on`/`draws_from`/`supersedes` follow `Folio_Ontology_Architecture.md`. |
| `folio graph explain` emits edges, exclusions, review_flags (§6.1, §13.9) | covered | explain envelope includes the node fields and exclusion list. |
| `folio graph path` directed, depth-bounded, total/alternate counts (§13.2, §13.4) | covered | path counts all eligible simple paths within depth; alternate = max(0, total − 1). |
| `folio graph affected` relation-aware, bounded, excluded_by_reason (§9, §13.7) | covered | affected aggregates exclusions by reason. |
| Supersedes-cycle finding normalized to smallest full id (§13.3) | covered | doctor finding subject_id is the smallest full id (GT-XCUT-03 → pricing-b, 0204<0205). |
| Cross-client privacy carve-out (§13.6) | covered | cross-client targets emitted as bare edges. |
| Deterministic candidate ordering (§13.1) | covered | candidates ascending full document id, bounded 50. |
| `canonical_graph_invalid` trigger defined (§13.5) | covered | distinct from `registry_corrupt` and per-edge diagnostics. |
| `--relation` choice set + bound rejection (§13.8) | covered | choice set pinned; out-of-range bounds reject at exit 2. |
| 14 frozen Tier-4 oracle scenarios reproduced | covered | focused graph-query suite reproduces the oracles. |

## Findings and closure

No code blocker was raised by this local pass. The focused graph-query, unit,
health, CLI, and packaging suites were green, and the read-only/no-artifact and
scope checks held.

## Verdict

**Approve for D.2** and draft-PR validation. Strict P3 remains explicitly false
until genuine external-family evidence exists.

## Subsequent D.2 correction note

The D.2 review board found four boundary defects this local pass did not: a
digest node used as a query endpoint was filtered as transit (peer); scope
classification read the registry rather than authoritative frontmatter, risking
a cross-client leak (alignment); `affected` `excluded_by_reason` double-counted a
node reached via two relation classes (adversarial); and a corrupt registry row
crashed with a raw `TypeError` instead of a structured envelope (adversarial).
D.4 corrected all four with regression tests, and the D.2 seats moved from
Request changes to the corrected posture. This note preserves the local
review's limitation rather than retroactively claiming it found those defects.
