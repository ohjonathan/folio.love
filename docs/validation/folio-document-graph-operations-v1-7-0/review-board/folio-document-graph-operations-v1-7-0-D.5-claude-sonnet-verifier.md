---
id: folio-document-graph-operations-v1-7-0-D.5-claude-sonnet-verifier
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.5
role: verifier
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

# Verification — folio-document-graph-operations-v1-7-0 / D.5 / verifier (assigned claude-sonnet)

## Verification boundary

Consumed the D.3 canonical verdict, the D.4 fix summary, and the corrected Phase
C/D.4 implementation tree. Independently re-ran each of the four D.2 blockers'
regression tests against the current tree and inspected that each regression
input reaches the corrected production branch rather than a test-only shim. No
implementation file was changed by this verifier.

## Per-blocker verification table

| D.2 blocker | Fix location | Regression test | Passes post-fix? | Evidence |
|---|---|---|---|---|
| DP-1 digest endpoint filtered as transit | `_transit_reasons` now exempts endpoints/seeds from the `digest_node`/unscoped exclusion (mirrors flagged exemption and oracle `if t != b`) | `tests/test_graph_queries_unit.py::test_digest_endpoint_is_exempt_from_transit_filter` | yes | direct-run |
| DA-1 scope classification not frontmatter-authoritative | `build_projection` reads client/engagement from frontmatter (authoritative) and redacts to a stub if cross-client by registry OR frontmatter | `tests/test_graph_queries_unit.py::test_stale_registry_cross_client_is_redacted_by_frontmatter` | yes | direct-run |
| DX-1 `affected` aggregation double count | `excluded_by_reason` deduped by node id under a single highest-precedence reason | `tests/test_graph_queries_unit.py::test_affected_aggregation_excluded_not_double_counted` | yes | direct-run |
| DX-2 corrupt registry row crashes without envelope | `_prepare` structural pre-check + `build_projection` guard → `canonical_graph_invalid` | `tests/test_graph_queries_unit.py::test_corrupt_registry_row_is_structured_error_not_crash` | yes | direct-run |

The four named regressions plus the should-fix corrections (explain exclusions
over the full pre-truncation edge set + node dedup; real post-truncation footer
count; override-flag help text; in-scope supersedes-cycle disclosure) all pass
on the current tree.

## Regression check

| Check | Result | Evidence |
|---|---|---|
| Full credential-free `tests/` suite | pass — **2481 passed, 5 skipped** | direct-run |
| Focused graph query/unit/health/CLI/packaging suites | pass | direct-run |
| No persisted graph/cache/index/sidecar artifact | pass — none present | direct-run |

## Scope-lock + secret-hygiene

- Paths touched outside the manifest allowed set: none.
- Forbidden paths present: none.
- `.folio.env` / `tests/validation/.env` present: no.
- Non-exempt forbidden-symbol matches on runtime surfaces: none.
- Live credentials or content-bearing provider calls used by this verifier: none.

## Draft-PR-only boundary

This verification authorizes the corrected tree to proceed to a **draft PR** for
Jonathan Oh's maintainer review only. It does not authorize marking the PR
ready, merging, tagging, publishing v1.7.0, or closing issue #92.

## Verdict

**Approve.** All four D.2 blockers are fixed and independently confirmed with
direct-run regression evidence; the full suite is green at 2481 passed, 5
skipped; scope, secret, and artifact hygiene pass. This is a warning-only
Claude-family verification of code readiness — it provides no cross-family
independence and does not certify strict P3.

## Notes

Isolated Claude-family (claude-opus) session standing in for the assigned
claude-sonnet verifier seat under the provider-limited fallback contract. The
provider-limited lifecycle verifier is expected to remain non-zero
(`review_pending` / provider-limited INCOMPLETE) because no receipt can
truthfully supply the blocked external-family evidence. No strict-P3 claim.
