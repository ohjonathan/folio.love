---
id: folio-document-graph-operations-v1-7-0-D.3-canonical-verdict
deliverable_id: folio-document-graph-operations-v1-7-0
phase: D.3
role: meta-consolidator
family: claude-opus
status: completed
verdict: approve_for_draft_pr
provider_limited_fallback: true
canonical_p3_evidence: false
strict_p3_certified: false
families_consulted: [claude-sonnet, claude-sonnet-ux]
verdicts_consulted:
  - review-board/folio-document-graph-operations-v1-7-0-D.2-claude-sonnet-peer.md
  - review-board/folio-document-graph-operations-v1-7-0-D.2-codex-alignment.md
  - review-board/folio-document-graph-operations-v1-7-0-D.2-gemini-adversarial.md
  - review-board/folio-document-graph-operations-v1-7-0-D.2-claude-sonnet-ux-product.md
consolidation_mode: external
preserved_blocker_ids: []
---

> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session (same family as author); external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# D.3 canonical implementation verdict — folio-document-graph-operations-v1-7-0

## Context

Consolidates the D.2 four-seat implementation review (peer, alignment,
adversarial, product) of the Phase C tree. All four seats returned "Request
changes." Four genuine blockers were raised (one peer, one alignment, two
adversarial); the product seat returned Request changes on human-output
UX-honesty should-fixes. Under the provider-limited fallback contract the D.2
seats ran in isolated Claude-family sessions distinct from the Phase C author
session; this is the disclosed author/consolidator overlap noted in the manifest
`self_review_caveats`.

## Family verdict table

| Seat (assigned → actual) | D.2 verdict | Material contribution |
|---|---|---|
| peer (claude-sonnet → claude-opus) | Request changes | Digest node used as query endpoint filtered as transit (DP-1). |
| alignment (codex → claude-opus) | Request changes | Scope classification not frontmatter-authoritative → cross-client leak risk (DA-1). |
| adversarial (gemini → claude-opus) | Request changes | `affected` aggregation double count (DX-1) and corrupt-registry crash with no envelope (DX-2). |
| product (claude-sonnet-ux → claude-opus) | Request changes | Human-output honesty should-fixes (footer count, help text, supersedes-cycle disclosure). |

## Finding adjudication

| Blocker | Canonical disposition | Closure (D.4) |
|---|---|---|
| DP-1 digest endpoint filtered as transit | resolved in D.4 | `_transit_reasons` exempts endpoints/seeds from the `digest_node`/unscoped exclusion, mirroring the flagged exemption and the oracle's `if t != b`; regression `test_digest_endpoint_is_exempt_from_transit_filter`. |
| DA-1 scope classification not frontmatter-authoritative | resolved in D.4 | `build_projection` reads client/engagement from frontmatter (authoritative) and redacts to a stub if cross-client by registry OR frontmatter; regression `test_stale_registry_cross_client_is_redacted_by_frontmatter`. |
| DX-1 `affected` aggregation double count | resolved in D.4 | dedup by node id under a single highest-precedence reason; regression `test_affected_aggregation_excluded_not_double_counted`. |
| DX-2 corrupt registry row crashes with no envelope | resolved in D.4 | `_prepare` structural pre-check + `build_projection` guard → `canonical_graph_invalid`; regression `test_corrupt_registry_row_is_structured_error_not_crash`. |

The should-fixes (explain exclusions over the full pre-truncation edge set +
node dedup; real post-truncation footer count; override-flag help text; in-scope
supersedes-cycle disclosure in human output) are all resolved in D.4. The
detailed change and regression mapping is preserved in `d4_fix_summary.md`.

## Preserved blockers

None. Every D.2 blocking and should-fix finding was resolved in D.4 and
confirmed by three independent D.5 verifier sessions with direct-run evidence.

## Downgraded blockers

None.

## Contradictions

No unresolved cross-seat contradiction. The four blockers were independent
(distinct code paths) and non-overlapping; the product should-fixes were
complementary UX-honesty items on the human formatter.

## Validation evidence

- D.4 post-fix full credential-free suite: 2481 passed, 5 skipped.
- Four named regression tests pass post-fix (see the finding adjudication table).
- No persisted graph/cache/index/sidecar artifact written.
- No live credential or content-bearing provider call used.

## Verdict

**Approve for D.5 verification and maintainer review in a draft PR.** No
preserved canonical implementation blocker after post-fix re-review. This is a
code-readiness verdict only: all D.2 seat reviews are authorized same-family
provider-limited fallback evidence, they do not satisfy external-family strict
P3, and this verdict must not be described as strict lifecycle closure. Jonathan
Oh's review of the draft PR remains the human gate; this run does not merge, tag,
publish v1.7.0, or close issue #92.
