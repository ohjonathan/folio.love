---
id: folio-document-graph-operations-v1-7-0-D.4-fix-summary
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.4
role: fix-author
family: claude-opus
status: completed
provider_limited_fallback: true
canonical_p3_evidence: false
strict_p3_certified: false
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# D.4 implementation-review fix summary

## Outcome

All four D.2 blockers and every D.2 should-fix were accepted and corrected. No
acceptance criterion was weakened and no 14-oracle scenario regressed. Post-fix
the full credential-free suite is green at **2481 passed, 5 skipped**, and each
fix carries a direct regression test.

## Corrections

| Finding | Severity | Correction | Regression evidence |
|---|---|---|---|
| DP-1 digest endpoint filtered as transit | Blocking | `_transit_reasons` (`folio/graph_queries.py`) now exempts query endpoints and seeds from the `digest_node` (and unscoped) exclusion, mirroring the existing flagged-transit exemption and the oracle's `if t != b` guard. `path X→D` (D a digest endpoint) now returns the path; `affected D` returns a real representative path. | `tests/test_graph_queries_unit.py::test_digest_endpoint_is_exempt_from_transit_filter` |
| DA-1 scope classification not frontmatter-authoritative | Blocking | `build_projection` (`folio/graph_projection.py`) now reads client/engagement from the document's **frontmatter** (authoritative) and redacts a target to a stub if it is cross-client by **either** the registry **or** the frontmatter, closing the stale-registry leak of title/tags/path. | `tests/test_graph_queries_unit.py::test_stale_registry_cross_client_is_redacted_by_frontmatter` |
| DX-1 `affected` aggregation double count | Blocking | `excluded_by_reason` is now deduped by node id under a single highest-precedence reason (digest dominates flagged), so a node reached via `depends_on` (digest_node) and `draws_from` (digest_aggregation) is counted once. | `tests/test_graph_queries_unit.py::test_affected_aggregation_excluded_not_double_counted` |
| DX-2 corrupt registry row crashes with no envelope | Blocking | `_prepare` (`folio/graph_queries.py`) gained a structural pre-check and `build_projection` a guard so a deck row missing required `RegistryEntry` fields yields a structured `canonical_graph_invalid` error envelope instead of a raw `TypeError`. | `tests/test_graph_queries_unit.py::test_corrupt_registry_row_is_structured_error_not_crash` |
| SF-1 explain exclusions incomplete / not deduped | Should-fix | `explain` now computes exclusions over the **full pre-truncation** edge set and dedups them by node, so the exclusion list is complete and non-repetitive. | Covered by the explain-path graph-query suite. |
| SF-2 human footer reports pre-truncation count | Should-fix | The human footer now uses the real **post-truncation emitted** count, so the summary matches the displayed body. | Covered by the CLI human-output suite. |
| SF-3 override flags lack help text | Should-fix | Help text added to the `path`/`affected` override flags (`folio/cli.py`), making their effect discoverable. | Covered by the CLI help/registration suite. |
| SF-4 in-scope supersedes cycle not disclosed | Should-fix | Human `path`/`affected` now disclose in-scope supersedes cycles crossed by the traversal. | Covered by the graph-query/CLI suite. |

## Validation summary

- Focused graph query/unit/health/CLI/packaging suites: pass.
- Full credential-free `tests/` suite: **2481 passed, 5 skipped**.
- No persisted graph/cache/index/sidecar artifact written.
- No live credential or content-bearing provider call used.

## Evidence limitation

These fixes close code findings only. They do not repair the review-family
diversity gap: the D.2 and D.5 seats are authorized same-family provider-limited
fallback evidence, `canonical_p3_evidence` remains false, and maintainer
draft-PR review remains required.
