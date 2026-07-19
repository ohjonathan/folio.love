---
id: folio-document-graph-operations-v1-7-0-D.5-codex-verifier
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.5
role: verifier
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

# Verification — folio-document-graph-operations-v1-7-0 / D.5 / verifier (assigned codex)

## Verification boundary

Independent second verifier session. Consumed the D.3 canonical verdict and D.4
fix summary; re-ran the four D.2 blocker regressions against the corrected tree
and traced each corrected production branch by static inspection. This session
is distinct from the D.4 author session. No implementation file was changed.

## Per-blocker verification table

| D.2 blocker | Fix location | Regression test | Passes post-fix? | Evidence |
|---|---|---|---|---|
| DP-1 digest endpoint filtered as transit | `_transit_reasons` exempts endpoints/seeds from `digest_node`/unscoped exclusion | `tests/test_graph_queries_unit.py::test_digest_endpoint_is_exempt_from_transit_filter` | yes | direct-run |
| DA-1 scope classification not frontmatter-authoritative | `build_projection` uses frontmatter client/engagement; cross-client stub if registry OR frontmatter cross-client | `tests/test_graph_queries_unit.py::test_stale_registry_cross_client_is_redacted_by_frontmatter` | yes | direct-run |
| DX-1 `affected` aggregation double count | dedup by node id under a single highest-precedence reason | `tests/test_graph_queries_unit.py::test_affected_aggregation_excluded_not_double_counted` | yes | direct-run |
| DX-2 corrupt registry row crashes without envelope | `_prepare` structural pre-check + `build_projection` guard → `canonical_graph_invalid` | `tests/test_graph_queries_unit.py::test_corrupt_registry_row_is_structured_error_not_crash` | yes | direct-run |

Static inspection confirms DP-1's fix reproduces the oracle's `if t != b`
endpoint guard, and DX-2's guard returns a structured `canonical_graph_invalid`
envelope rather than propagating `TypeError`.

## Regression check

| Check | Result | Evidence |
|---|---|---|
| Full credential-free `tests/` suite | pass — **2481 passed, 5 skipped** | direct-run |
| Focused graph query/unit/health/CLI/packaging suites | pass | direct-run |
| No persisted graph/cache/index/sidecar artifact | pass — none present | direct-run |

## Scope-lock + secret-hygiene

- Changed paths outside manifest scope: none.
- Forbidden paths: none present.
- Temporary credential files (`.folio.env`, `tests/validation/.env`): absent.
- Non-exempt forbidden-symbol matches: none.
- Live credentials / content-bearing calls by this verifier: none; no repository
  content was transmitted to any external provider.

## Draft-PR-only boundary

Authorizes a **draft PR** for maintainer review only. No merge, ready-mark, tag,
publication, or issue-#92 closure is authorized by this verification.

## Verdict

**Approve.** The four D.2 blockers are closed and confirmed with direct-run
regressions; the full suite passes at 2481 passed, 5 skipped; scope/secret/
artifact hygiene is clean. This is a warning-only substitute for the
route-blocked Codex verifier seat: it provides no cross-provider independence and
does not certify strict P3.

## Notes

Isolated Claude-family (claude-opus) session standing in for the route-blocked
Codex verifier seat (see `external_provider_blockage.md`). The provider-limited
lifecycle verifier is expected to remain non-zero (provider-limited INCOMPLETE).
No strict-P3 claim.
