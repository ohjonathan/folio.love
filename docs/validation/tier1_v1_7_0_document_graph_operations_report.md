# Tier-1 Validation Report — Folio v1.7.0 document graph operations

- **Deliverable:** `folio-document-graph-operations-v1-7-0`
- **Date:** 2026-07-18
- **Validator:** claude-opus (orchestrator), provider-limited fallback
- **Scope:** `folio graph explain` / `path` / `affected` + `supersedes_cycle`
  doctor finding + graph-envelope JSON + active-engagement scope resolution
- **Version:** 1.7.0 (from 1.6.0)
- **Live LLM/provider calls:** 0

## Summary

The complete Graphify-inspired read-only document-graph query slice (PR #89) is
implemented across three new modules (`folio/graph_scope.py`,
`folio/graph_projection.py`, `folio/graph_queries.py`), a `supersedes_cycle`
finding added to `folio/graph.py`, and three CLI subcommands in `folio/cli.py`.
All 14 frozen Tier-4 scenario oracles reproduce exactly. The full credential-free
suite passes. A four-lens adversarial D.2 review surfaced four genuine boundary
defects invisible to the 14 gold scenarios; all four were fixed (D.4) and
regression-tested. Implementation correctness is proven; **market demand is not**
— the Tier-4 traversal-demand signal remains NOT EVALUATED and is an accepted
product-owner risk (Issue #92).

## Test counts

| Suite | Result |
|---|---|
| Focused graph suite (`test_graph.py`, `test_graph_cli.py`, `test_graph_queries.py`, `test_graph_queries_unit.py`, `test_packaging.py`) | **108 passed** (94 at D.6; +13 post-D.6 corrective regression tests) |
| New graph-query tests (`test_graph_queries.py` + `test_graph_queries_unit.py`) | 24 + 32 = 56 |
| Full credential-free suite (`pytest tests/`) | **2494 passed, 5 skipped** (2481 at D.6; +13 corrective regression tests; 2477 pre-slice) |

## The 14 Tier-4 scenario results

| Scenario | Intent | Result |
|---|---|---|
| GT-EXP-01 | explain hub `investment-thesis` full context | ✅ out=3 (depends_on→ctx, draws_from→market-sizing, relates_to→market-hypothesis); in=9 (7 draws_from incl. flagged digest badged, 2 impacts) |
| GT-EXP-02 | explain flagged seed `customer-refs` | ✅ review_status=flagged, review_flags=[unvalidated_claim_slide_3]; out=0; in=draws_from←valuation |
| GT-EXP-03 | ambiguous title "Market sizing model" | ✅ `ambiguous_title` refusal, candidates={market-sizing, market-sizing-draft}, exit 1, no traversal |
| GT-EXP-04 | explain superseded `draft-deck` | ✅ out=0; in=supersedes←final-deck |
| GT-PATH-01 | path `final-deck → market-sizing` | ✅ 3 paths; representative final-deck→investment-thesis→market-sizing; alternates=2 |
| GT-PATH-02 | reverse `market-sizing → final-deck` | ✅ no directed path; total=0; exit 0 (success) |
| GT-PATH-03 | `final-deck → g-tam` (growth225) | ✅ `endpoint_out_of_scope`, out_of_scope_endpoints=1, exit 1 (fires before traversal) |
| GT-AFF-01 | affected `valuation` | ✅ {final-deck}; digest excluded |
| GT-AFF-02 | affected `market-sizing` `--hub-threshold 5` | ✅ {final-deck, investment-thesis, valuation}; hub=investment-thesis (fanout 6); hidden={ops-memo, risk-memo, steerco-update, synergy-memo} |
| GT-AFF-03 | affected flagged seed `customer-refs` | ✅ {final-deck, valuation}; flagged seed allowed; digest excluded |
| GT-AFF-04 | affected unscoped `ref_dd-interview-guide-template` | ✅ `endpoint_out_of_scope`, exit 1 (no partial set) |
| GT-XCUT-01 | no active engagement | ✅ `scope_ambiguous`, candidates=[clienta_ddq126, clienta_growth225, clientb_mktent124], exit 1 |
| GT-XCUT-02 | explain `market-sizing` cross-client relates_to | ✅ out=supersedes→market-sizing-draft (title shown) + relates_to→tam-model (**title redacted to None**, excluded); in=draws_from←{investment-thesis, valuation, digest} |
| GT-XCUT-03 | supersedes cycle from `pricing-a` | ✅ high-severity `supersedes_cycle` doctor finding naming {pricing-a, pricing-b}, subject_id=pricing-b (smallest full id) |

All reproduced by `tests/test_graph_queries.py` (one test per GT id) against a
real Folio library built from the frozen oracle's `NODES`/`EDGES`
(`tests/graph_fixtures.py`).

## Build measurements (recorded here only; authorize no persistence)

Measured on the 22-node gold corpus (active engagement `clienta_ddq126`):

| Metric | Value |
|---|---|
| Documents (registry decks) | 22 |
| Projection nodes | 22 |
| Projection edges | 35 |
| Supersedes cycles detected | 1 |
| Clean-build wall time (median of 50, rebuilt per query) | ~4.8 ms |
| Peak build memory (tracemalloc, single build) | ~95 KiB |

The projection is rebuilt in memory on every invocation; these numbers are
observational only and are not written anywhere by the product.

## Deterministic-output check

Repeated `--json` invocations of `explain`, `path`, and `affected` over
unchanged canonical state produce **byte-identical** output
(`test_deterministic_repeated_json_is_byte_identical`, plus manual `diff`). The
envelope key order is fixed (`test_envelope_key_order_is_stable`):
`schema_version, command, ok, scope, trust_override_active,
aggregation_override_active, exclusions, bounds, diagnostics, result, error`;
`schema_version` = `1.0`. `ensure_ascii=True`, all lists sorted by total keys,
no timestamps/durations/memory/absolute-paths/addresses.

## No-write / no-generated-artifact proof

`test_library_state_and_files_unchanged_after_queries` hashes `registry.json`
and every note before and after a full sweep of all three commands and asserts
(a) the library file list is unchanged (no generated graph/cache/index/sidecar)
and (b) the byte-hash of the library is identical. Queries take no lock and open
no file for writing.

## No proposal-state / privacy checks

- `test_pending_proposals_are_not_read_as_edges`: a pending
  `_llm_metadata.<producer>.axes.relationships.proposals` entry never becomes a
  canonical edge.
- `test_stale_registry_cross_client_is_redacted_by_frontmatter` (D.4): a doc that
  is cross-client by frontmatter is redacted to a bare-id stub (no title/tags/path)
  and is not resolvable by title in the active scope.
- GT-XCUT-02: cross-client `relates_to` target disclosed as bare id only.

## Exclusions and overrides

Default traversal excludes flagged transit, digest-aggregation edges/digest
nodes, cross-engagement nodes, and (always) cross-client and unscoped nodes.
`--include-flagged`, `--include-aggregation`, and `--cross-engagement` are
independent opt-ins; a flagged digest transit requires both flag overrides
(`test_aggregation_override_includes_digest_transit`). Exclusion counts use a
single highest-precedence reason per node (no double counting, §13.7).

## Lifecycle and review

- Design: Phase A spec v1.1 (§13 consolidation), B.1 four-lens review (all
  "Request changes" → convergent findings resolved), B.2 re-review (Approve),
  B.3 canonical verdict (approve, no preserved blockers).
- Implementation: D.1 local review, D.2 four-lens review (four genuine blockers),
  D.3 canonical verdict, D.4 fixes (all four + should-fixes, regression-tested),
  D.5 three verifier sessions, D.6 final approval (draft-PR-only).
- **Strict P3 is NOT certified.** External-provider review diversity
  (Codex/Gemini) was harness-blocked by the read-only, cross-provider-forbidding
  route profile; `glm` is absent; all lenses ran on the author's own Claude
  family in isolated sessions. This is disclosed in the manifest
  `provider_limited_review_exception`, hash-bound in
  `external_provider_blockage.md`, and reflected by `verify-lifecycle
  --mode provider-limited-fallback` reporting the run as INCOMPLETE. Maintainer
  PR review is the release gate.

## Known limitations / accepted risks

- **Demand is NOT EVALUATED** (Issue #92). These operations are correct and safe;
  demand for them is unproven. Implementation correctness does not prove demand.
- Cross-provider strict-P3 review was not achievable in this environment (see
  above); reviews are genuine but same-family, warning-only.
- Title-based seed resolution matches within the active engagement's in-scope
  projection; same-client cross-engagement endpoints must be referenced by exact
  id (documented in spec §13; exact-id resolution works).
- `GT-AFF-04` global-reference (unscoped) inclusion remains deferred by design
  (refused as out-of-scope), pending a future inclusion policy.

## Post-D.6 corrective pass (maintainer review of PR #94)

Three maintainer-review blockers were corrected in a narrowly scoped pass (no new
features/scope/dependencies; provider-limited lifecycle status unchanged):

1. **Hub-threshold now enforced in `graph path`** — a non-endpoint node whose
   eligible forward out-degree (after relation/scope/flagged/aggregation
   filtering) meets `--hub-threshold` is disclosed (`result.hubs`) but not
   expanded, so the threshold changes path reachability; exact source/target
   endpoints are exempt. `affected` representative/alternate paths now share the
   reverse traversal's hub-suppressed reachable graph and never route through a
   hub the reverse search refused to expand.
2. **`registry_corrupt` taxonomy** — a missing OR malformed `registry.json` now
   returns `registry_corrupt` (exit 1, `ok:false`, no duplicate stderr under
   `--json`) for all three commands, instead of a misleading `scope_not_found`.
3. **`affected.alternate_path_count`** now counts only additional paths of the
   representative's minimum length (`max(0, #shortest − 1)`), not all simple paths.

Reproductions now pass: 13 new regression tests (path-hub blocking/allowing/
endpoint-exemption/determinism; affected hub-route consistency; parameterized
missing+malformed registry across all three commands; affected alternate-count
0-and-1 cases). Focused suite 108 passed; full suite 2494 passed / 5 skipped;
`git diff --check` clean; `gate-preflight --all` 18/18.

## Verdict

Implementation complete and correct against the frozen acceptance contract plus
the three corrected review blockers; full suite green; no persistence, no
proposal reads, no cross-client disclosure, no new dependency. Ships as a
**draft PR** for maintainer review; Issue #92 remains open; no merge/tag/publish.

## Artifacts

| Artifact | Path |
|---|---|
| Spec | `docs/specs/v1.7.0_folio_document_graph_operations_spec.md` |
| Implementation prompt | `docs/specs/v1.7.0_folio_document_graph_operations_implementation_prompt.md` |
| Manifest | `frameworks/manifests/folio-document-graph-operations-v1-7-0.yaml` |
| Tracker | `docs/trackers/folio-document-graph-operations-v1-7-0.md` |
| Review board + verdicts | `docs/validation/folio-document-graph-operations-v1-7-0/` |
| Blockage evidence | `docs/validation/folio-document-graph-operations-v1-7-0/external_provider_blockage.md` |
| Session log | `docs/validation/tier1_v1_7_0_document_graph_operations_session_log.md` |
| Chat log | `docs/validation/tier1_v1_7_0_document_graph_operations_chat_log.md` |
| Prompt | `docs/validation/tier1_v1_7_0_document_graph_operations_prompt.md` |
