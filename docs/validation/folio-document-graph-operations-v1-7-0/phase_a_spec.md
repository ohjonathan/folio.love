---
id: folio-document-graph-operations-v1-7-0-phase-a-spec
deliverable_id: folio-document-graph-operations-v1-7-0
phase: A
role: spec-author
family: claude-opus
type: spec
status: completed
version: 1.1
ontos_schema: folio-doc-v1
curation_level: authored
generated_by: folio-document-graph-operations-v1-7-0 lifecycle
depends_on:
  - graphify_lessons_for_folio
  - folio_ontology_architecture
  - doc_02_product_requirements_document
---

# Spec v1.1 — Folio v1.7.0 document graph operations

> Spec v1.1 incorporates the B.1 design-review consolidation. All resolved
> ordering/normalization/counting ambiguities are pinned in §13; the four
> independent B.1 seats' contradictions between the frozen §11 oracle's
> short-name display and this spec's deterministic full-id rules are resolved in
> favor of deterministic full-id keys (the oracle's short names are illustrative
> display, not the product's candidate encoding).

## 1. Overview

Folio v1.7.0 adds three read-only, query-time graph operations over the
canonical document graph:

- `folio graph explain <id-or-title>` — complete one-hop canonical context for a
  document.
- `folio graph path <source> <target>` — one deterministic shortest **directed**
  dependency path.
- `folio graph affected <id-or-title>` — bounded, relation-aware reverse
  dependency impact set.

All three build a fresh **in-memory** directed multi-edge projection of canonical
Folio state on every invocation. Frontmatter and `registry.json` are the only
sources of truth. Nothing is ever persisted: no graph, cache, index, telemetry
record, database, manifest, or sidecar is written, and no LLM call is made.

The slice is deliberately a **read/traversal** surface. It does not author,
infer, backfill, or promote relationships; existing relation writers are
untouched. The product-owner authorization proceeds with this direction while
retaining demand uncertainty (Tier-4 `NOT EVALUATED`) as an accepted risk.
Implementation correctness does **not** establish market demand.

Risk level is **moderate–high** because the surface reads managed frontmatter
across engagements, must preserve Folio's canonical-state, trust, privacy
(cross-client), review, and cross-client boundaries, and must produce
byte-identical machine output. The lifecycle runs under a documented
provider-limited review exception; same-provider/limited-diversity review
artifacts are warning-only and do not certify strict P3. The draft PR requires
maintainer review before any merge or release.

## 2. Scope

### 2.1 In scope

- [ ] Bump package and runtime versions to `1.7.0`.
- [ ] Active-engagement scope resolution shared by all three commands.
- [ ] A clean in-memory directed multi-edge projection over canonical state,
  rebuilt every invocation.
- [ ] `folio graph explain <id-or-title>` auditing all six recognized relations.
- [ ] Directed `folio graph path <source> <target>` over `depends_on` +
  `draws_from` only.
- [ ] Bounded, relation-aware `folio graph affected <id-or-title>` reverse
  traversal over `depends_on` + `draws_from` only, with hub suppression.
- [ ] A deterministic high-severity `supersedes_cycle` finding added to the
  existing `folio graph doctor`.
- [ ] Graph-envelope JSON schema `1.0` with byte-identical default output and
  stable domain error codes/exit codes.
- [ ] README graph-operations section, CHANGELOG entry, CLI help, and the
  required validation quartet.

### 2.2 Out of scope (explicit non-goals)

Proposal overlays; `folio graph query`; semantic search; entity/org traversal;
relation-capture commands; automatic relation proposals; structured-evidence
migration; persistence or caching; incremental graph builds; `affected
--changes`/`--stale`; communities or centrality; `folio ready`; generalized
lineage/history commands; review queues; adjudication; briefs; claim-level
impact; MCP, server, HTML, or GraphML output. Merge, tag, publish, or Issue #92
closure are out of scope; the deliverable ends at a draft PR.

### 2.3 Preserved behavior (must not regress)

`folio graph status`; `folio graph doctor` (existing findings); `folio links`;
`folio search`; `folio synthesize`; `folio analysis init`; `folio digest`. All
existing relation writers (direct frontmatter, `folio analysis init`, `folio
digest`, `folio links confirm`) remain unchanged.

## 3. Canonical boundary and invariants

- Frontmatter + `registry.json` are the only graph sources of truth; the
  projection is rebuilt in memory for every invocation.
- **Never** write any graph, cache, index, telemetry, database, manifest, or
  sidecar. Library byte-state (registry + every note) is identical before and
  after any query. No new files are created.
- Do **not** read pending proposals, semantic-discovery state, document bodies
  for relationship inference, `entities.json`, or external corpora.
- No LLM calls from graph operations. No graph or database dependency is added.
- No inference, backfill, or automatic promotion of relationships.
- An engagement with zero canonical dependency edges is valid: return an
  explicit empty result; never fabricate topology.

## 4. Recognized relations

| Relation | Direction | Cardinality | Semantics |
|---|---|---|---|
| `depends_on` | dependent → prerequisite/context | list | dependency |
| `draws_from` | consumer → source/evidence | list | dependency |
| `impacts` | interaction → changed space document | list | interaction |
| `supersedes` | replacement → prior version | singular | versioning |
| `relates_to` | stored source → target | list | topical (non-directional semantics) |
| `instantiates` | instance → template | singular | templating |

`explain` audits all six. `path` and `affected` traverse **only** `depends_on`
and `draws_from`. No other relation is ever treated as a universal dependency or
causal edge. A module-local recognized-relations table governs cardinality and
malformed-value handling (the runtime `is_singular_relationship` helper omits
`instantiates` and must not be relied on here).

## 5. Active-engagement resolution

Resolve exactly one `(client, engagement)` pair, using canonical fields (not path
prefixes), in this order:

1. Explicit `--scope CLIENT/ENGAGEMENT`.
2. Exact `defaults.client` **and** `defaults.engagement` from `folio.yaml`.
3. The only distinct non-empty `(client, engagement)` pair in the registry.

Zero or ambiguous candidates are refused with a sorted, bounded, actionable
response. Refusal codes:

- `scope_required` — nothing resolvable, malformed `--scope` argument, or no
  scoped documents.
- `scope_not_found` — an explicit `--scope`/defaults pair absent from the
  registry.
- `scope_ambiguous` — tier-3 resolution finds more than one candidate.

Default traversal includes only the active engagement. `--cross-engagement` may
include other engagements **for the same client**. Cross-client traversal is
impossible in v1.7.0. Unscoped reference documents (engagement absent) are never
traversal members.

## 6. Node and edge models

### 6.1 Node record

ID; title; library-relative path; type and subtype; client; engagement;
authority; curation level; review status; extraction confidence; tags; and a
deterministic source fingerprint.

- Trust-critical display fields (`review_status`, `review_flags`, `client`,
  `engagement`) are read from frontmatter (registry can be stale); the registry
  supplies enumeration, `source_hash`, and the id set.
- **Source fingerprint** = registry `source_hash` when available. For
  source-less documents, `sha256:` of a `sort_keys` JSON payload over enumerated
  node fields (sorted tags/flags), normalized canonical relations, and matching
  confirmation-receipt **identity** fields only. Never include absolute paths,
  mtimes, receipt timestamps/source, versions, unrelated LLM metadata, or
  process-local values.

### 6.2 Edge record

Source and target IDs; relation; stored direction; origin class; relative source
path; source frontmatter field; source and target review status; trust posture;
optional confirmation metadata; traversal eligibility; and exclusion reasons.

- Preserve parallel typed edges and reciprocal edges. Normalize duplicate targets
  only within one exact `(source, relation, target)` tuple.
- Malformed relationship values become explicit diagnostics and are excluded
  (`malformed_relation_item`, `malformed_relation_field`,
  `singular_relation_multivalued`, `self_referential_relation`).
- Orphaned canonical edges (target absent from the registry) remain visible in
  `explain` (and emit `orphaned_canonical_relation`) but are never traversed.

### 6.3 Origin class (exactly three observable)

- `proposal_promoted` — a matching confirmation receipt exists at
  `_llm_metadata.links.confirmed_relationships[]`.
- `digest_aggregation` — analysis/digest `draws_from` edge on a `subtype: digest`
  document.
- `legacy_or_unattributed` — otherwise.

`human_authored` is never guessed. If a digest edge also has a confirmation
receipt, the origin remains `digest_aggregation` and confirmation metadata is
exposed separately.

### 6.4 Trust posture

`ok`, `flagged_source`, `flagged_target`, `flagged_both`. The builder may scan
managed frontmatter to discover incoming edges, but output must not disclose
cross-client titles, paths, or metadata. For a cross-client target, retain only
the target ID already present in the in-scope source's canonical frontmatter,
plus aggregate exclusion counts; incoming-edge discovery is restricted to
same-client sources and cross-client incoming edges collapse to aggregate counts.

## 7. Shared seed resolution

Exact registry ID wins (checked against the full registry: a valid but
out-of-scope ID yields `endpoint_out_of_scope`, not `seed_not_found`). Otherwise
Unicode-NFC + casefold **exact-title** matching inside the authorized projection:
one match resolves; zero → `seed_not_found`; more than one → `ambiguous_title`
with sorted candidates. No substring, fuzzy, semantic, or LLM matching. Exact
flagged seeds and path endpoints are allowed and visibly flagged; flagged
non-endpoint transit is excluded unless `--include-flagged`.

## 8. Traversal controls and bounds

- Default relation order `depends_on` then `draws_from`; repeatable `--relation`
  narrows to either or both.
- Digest-aggregation edges and digest nodes are excluded as transit unless
  `--include-aggregation`. A flagged digest transit requires both
  `--include-aggregation` and `--include-flagged`.
- Hub threshold default 50 eligible adjacent traversal edges; `--hub-threshold`
  accepts `1..500`. Hub degree is computed **after** relation, scope, flagged,
  and aggregation filtering. A discovered hub remains in results but is not
  expanded; exact seeds are never suppressed. Hub IDs, fanout, and hidden
  candidates are disclosed.
- Every traversal is cycle-safe (simple paths; cycle rotation normalized to the
  lexicographically smallest ID). An in-scope `supersedes` cycle produces a
  deterministic high-severity `supersedes_cycle` finding from `folio graph
  doctor`; `path`/`affected` disclose the cycle but continue (they do not
  traverse `supersedes`).
- Bounds: traversal depth default 3 / hard max 8; result-or-edge limit default 50
  / hard max 500; hub threshold default 50 / hard max 500; alternate
  path count (all eligible simple paths within depth) cap 500 with truncation
  disclosure; human output max 12,000
  characters, truncated only at record boundaries with an actionable footer
  (emitted and total counts, all applied bounds, and the exact option for
  requesting more). JSON is not character-truncated but remains bounded by depth,
  result, and path-count limits.

## 9. Commands

```
folio graph explain <id-or-title> [--scope CLIENT/ENGAGEMENT]
                    [--include-flagged] [--limit N] [--json]

folio graph path <source> <target> [--scope CLIENT/ENGAGEMENT]
                 [--relation RELATION]... [--max-depth N]
                 [--hub-threshold N] [--include-flagged]
                 [--include-aggregation] [--cross-engagement] [--json]

folio graph affected <id-or-title> [--scope CLIENT/ENGAGEMENT]
                     [--relation RELATION]... [--max-depth N]
                     [--limit N] [--hub-threshold N]
                     [--include-flagged] [--include-aggregation]
                     [--cross-engagement] [--json]
```

### 9.1 `explain`

Emits complete one-hop incoming and outgoing canonical context: relation and
stored direction; origin and confirmation metadata; relative source path and
frontmatter field; trust posture; traversal eligibility; scope exclusions; orphan
and malformed-edge diagnostics; cycle warnings; truncation disclosure. Hub
suppression does not apply. Default edge limit 50; hard maximum 500.

### 9.2 `path`

Follows stored source-to-target direction only; never silently reverses an edge
or describes an undirected connection as a dependency/causal chain. Returns one
deterministic shortest eligible path, ordering equal-length paths
lexicographically by their complete hop sequence, plus a capped count of
additional paths. `total_path_count` counts **all** eligible simple directed
paths within depth (not only shortest-length paths; cap 500);
`alternate_path_count = max(0, total_path_count − 1)`. "No path" is a successful
empty result (exit 0) with `total_path_count = 0`, `alternate_path_count = 0`,
and `representative_path = null`. An out-of-scope endpoint is refused with
`endpoint_out_of_scope` **before** traversal (distinct from no-path), even when a
forbidden direct edge exists.

### 9.3 `affected`

Reverse-traverses selected dependency relations. Results are sorted by minimum
depth then node ID. Each result contains affected node metadata; minimum depth;
one deterministic representative stored-direction path back to the seed; a capped
alternate-shortest-path count; and trust, scope, origin, hub, and truncation
disclosures. The seed is never its own affected result. Hidden candidates =
`(⋃ hub blocked predecessors) \ final affected set`, computed as a post-pass.

## 10. JSON envelope (schema 1.0)

Stable top-level order: `schema_version`, `command`, `ok`, `scope`,
`trust_override_active`, `aggregation_override_active`, `exclusions`, `bounds`,
`diagnostics`, `result`, `error`. Default JSON is byte-identical across repeated
invocations: no timestamps, durations, memory values, absolute paths, object
addresses, or nondeterministic ordering. Successful responses set `ok: true`,
populate `result`, and set `error: null`. Domain failures set `ok: false`,
`result: null`, and `error: {code, message, candidates}`. Under `--json`, domain
errors are emitted to stdout with no duplicate prose on stderr.

Minimum stable domain codes: `registry_corrupt`, `scope_required`,
`scope_not_found`, `scope_ambiguous`, `seed_not_found`, `ambiguous_title`,
`endpoint_out_of_scope`, `canonical_graph_invalid`.

Exit codes: `0` success (including no path or no affected documents); `1` domain,
scope, canonical-input, or graph-integrity error; `2` Click syntax/type
validation error.

## 11. Acceptance: Tier-4 scenario oracles

The 14 frozen scenarios in
`tests/validation/tier4_graph_traversal_demand_oracles.py` (active engagement
`clienta_ddq126`) are converted into executable product tests and must reproduce
their exact intent:

- Explain: GT-EXP-01 hub context; GT-EXP-02 flagged seed; GT-EXP-03 ambiguous
  title refusal (`[market-sizing, market-sizing-draft]`); GT-EXP-04 supersession
  backlink.
- Path: GT-PATH-01 three directed paths (representative via investment-thesis,
  2 alternates); GT-PATH-02 reverse no-path (exit 0); GT-PATH-03 out-of-scope
  endpoint refusal with the injected-forbidden-edge robustness control.
- Affected: GT-AFF-01 `{final-deck}`; GT-AFF-02 threshold-5 hub
  (`{final-deck, investment-thesis, valuation}`, hub `investment-thesis`, 4
  hidden); GT-AFF-03 flagged seed `{final-deck, valuation}`; GT-AFF-04 unscoped
  seed refusal.
- Cross-cutting: GT-XCUT-01 active-scope ambiguity (`[clienta_ddq126,
  clienta_growth225, clientb_mktent124]`); GT-XCUT-02 cross-client `relates_to`
  disclosure/exclusion; GT-XCUT-03 `supersedes` cycle health
  (`(pricing-a, pricing-b)`).

These fixtures prove correctness, not demand.

## 12. Performance and release

During validation, measure document count, edge count, clean-build wall time, and
peak memory. Record only in the validation report; measurements authorize no
persistence. Bump versions to `1.7.0`; update README, CHANGELOG, and command
help. Land one draft PR against `main` linking PR #89 and Issue #92; do not merge
or close Issue #92.

## 13. Determinism and ordering clarifications (B.1 consolidation)

The four independent B.1 seats surfaced ambiguities where the spec's prose did
not pin an ordering/normalization/counting rule. These are resolved as follows;
the frozen §11 oracle uses short names for human display, which are illustrative
— the product encodes candidates and identifiers as full document ids.

1. **Candidate sort key.** Every refusal candidate list (`ambiguous_title`,
   `scope_ambiguous`, `scope_not_found`) is sorted **ascending by full document
   id** (for scope refusals, by full engagement id) and bounded to at most 50
   entries. GT-EXP-03's product candidates are therefore
   `[…_20260209_market-sizing-draft, …_20260210_market-sizing]`; the oracle's
   `[market-sizing, market-sizing-draft]` is short-name display of the same set.
2. **Alternate path count.** `total_path_count` counts all eligible simple
   directed paths within depth (cap 500); `alternate_path_count = max(0,
   total_path_count − 1)`. The word "shortest" is not part of this count. GT-PATH-01
   → total 3, alternates 2; GT-PATH-02 → 0 and 0.
3. **Supersedes-cycle normalization.** A cycle is rotation-normalized to start at
   its **lexicographically smallest full document id**; the `supersedes_cycle`
   doctor finding's `subject_id` is that smallest id. For GT-XCUT-03 the members
   are `{pricing-a, pricing-b}` and `subject_id` is the `…_20260204_pricing-b`
   id (0204 < 0205).
4. **Depth unit.** Traversal depth is measured in **edges/hops** and is
   inclusive: at default depth 3 a 3-edge path is within bounds.
5. **Error taxonomy.** `registry_corrupt` fires when `registry.json` is missing
   or unparseable. `canonical_graph_invalid` fires when the registry loads but a
   deck row is not a mapping (structural invalidity). Malformed relation values,
   orphaned edges, and duplicates are **recoverable per-edge diagnostics** that
   leave `ok: true`.
6. **Cross-client edge fields.** For a cross-client target no trust posture is
   computed and no target `review_status` is read or emitted; the edge exposes
   only the target id already present in the in-scope source's frontmatter.
7. **Exclusion-reason precedence.** A node excluded for multiple reasons is
   tallied under exactly one, highest-precedence reason (cross_client >
   orphaned > unscoped > digest/aggregation > cross_engagement > flagged); no
   double counting. Digest dominates flagged (matching the oracle's treatment of
   the flagged digest node as `excluded_digest`).
8. **`--relation` values.** Accepts only `depends_on` and `draws_from`
   (repeatable); any other value is a Click validation error (exit 2). Bounds
   flags (`--max-depth`, `--limit`, `--hub-threshold`) reject out-of-range values
   (exit 2) rather than silently clamping; the applied value is echoed in
   `bounds`.
9. **`review_flags`** is part of the node record (§6.1) alongside `review_status`.
