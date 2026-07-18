---
id: graphify_lessons_for_folio
type: report
status: complete
created: 2026-07-16
updated: 2026-07-17
depends_on:
  - folio_ontology_architecture
  - doc_04_implementation_roadmap
  - doc_02_product_requirements_document
  - doc_06_prioritization_matrix
  - tier4_discovery_proposal_layer_spec
concepts:
  - graph_projection
  - graph_query
  - provenance
  - trust_governance
  - incremental_indexing
---

# Graphify Lessons for Folio

## Executive Summary

Graphify demonstrates a compelling graph-shaped **read experience** for agents:
deterministic structural extraction, incremental graph construction, bounded
queries, path explanation, and reverse-impact analysis. Folio should borrow
those ideas without adopting Graphify's graph representation as canonical
state.

Folio already has the stronger **write and governance model**. Frontmatter and
registries are canonical; probabilistic discoveries become reviewable
proposals; authority, curation, review status, and extraction confidence remain
independent; and human decisions persist across reruns. Replacing that model
with a generated `graph.json` or graph database would weaken Folio's
portability, auditability, and trust boundary.

The recommended direction is therefore deliberately smaller than the first
draft of this report:

> First prove demand with 10–15 representative consulting scenarios. If they
> justify traversal, build a clean, in-memory, document-only projection over
> Folio's canonical state and expose only auditable `explain`, directed `path`,
> and relation-aware `affected` operations. Keep proposal overlays, corpus
> retrieval, entity traversal, caching, and persistent graph infrastructure out
> of P0 until their separate contracts and evidence gates are satisfied.

This is an architectural recommendation, not a commitment to a release or a
specific graph library. It also does not claim to fulfill Folio's existing
entity-oriented org-traversal requirement; the missing document-to-entity
relationship contract must be resolved first.

## Scope and Method

The review examined Graphify-Labs/graphify's default `v8` branch at commit
[`cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780`](https://github.com/Graphify-Labs/graphify/commit/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780),
dated 2026-07-15. The reviewed checkout declared version `0.9.17`.

The analysis covered:

- extraction and graph-construction architecture
- caching, incremental updates, and deletion behavior
- graph representation and provenance
- CLI, MCP, search, path, explanation, and impact surfaces
- experiential feedback and derived sidecars
- security, privacy, CI, benchmarks, and recent correctness issues
- alignment with Folio's ontology, proposal layer, graph operations, search,
  and synthesis roadmap

The upstream test suite was not rerun. Source, documentation, CI configuration,
release notes, benchmarks, and issue evidence were inspected directly.

This is intentionally the first source-linked architectural assessment under
`docs/reports/`. The report type was chosen because the artifact compares an
external implementation with Folio's requirements and recommends gated next
steps; it does not amend a product requirement or approve an implementation.

## Comparative Assessment

| Area | Graphify | Folio today | Lesson |
|---|---|---|---|
| Canonical graph state | Persisted node-link graph is the operational source for queries and exports | Frontmatter and registries are canonical | Keep Folio's canonical model; derive the query graph |
| Extraction | Deterministic AST extraction for code; semantic extraction for documents and media | Deterministic metadata plus governed LLM extraction | Continue deterministic-first processing and route probabilistic output through proposals |
| Read experience | Query, explain, path, community, neighborhood, and reverse impact | Graph health, proposal search, and structural proposal synthesis | This is the largest transferable product opportunity |
| Governance | Source location, confidence, inference labels, and derived feedback | Authority, curation, review status, trust gates, lifecycle, and rejection memory | Do not flatten Folio's richer trust model |
| Incremental updates | Hashing, per-source replacement, deletion pruning, checkpointing, and intended retry behavior | Existing fingerprints and pipeline caches, but no general traversable projection | Keep a clean rebuild as P0; borrow update invariants only if measured build cost later justifies persistence |
| Deployment breadth | Many languages, providers, stores, exporters, servers, and agent platforms | Intentionally narrow, portable Markdown product | Prove the core query value before expanding integration surface |

### Where Graphify Is Strongest

#### 1. Deterministic Structure Before Semantic Inference

Graphify extracts code structure locally with tree-sitter and reserves semantic
processing for content that requires it. This is a sound separation of concerns:
deterministic relationships are reproducible and cheap, while inferred
relationships remain identifiable as probabilistic output. See the
[`README` pipeline overview](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/README.md#L25-L29).

For Folio, the equivalent is not AST parsing. It is deterministic projection of
document IDs, frontmatter relations, entity-registry identities, engagement
scope, trust metadata, and source paths before any semantic retrieval or
relationship inference occurs.

#### 2. Query Primitives Designed for Agents

Graphify's strongest product idea is not graph generation; it is the query
surface built on top. It supports bounded graph retrieval, node explanation,
shortest paths, neighborhoods, community lookup, statistics, and reverse-impact
analysis through a combination of CLI and MCP surfaces. In the inspected
commit, reverse impact is a CLI surface; neighborhoods, communities, statistics,
and shortest path are exposed through MCP. Query traversal suppresses hubs,
limits traversal, applies context filters, and renders within an output budget.
See the [query and traversal implementation](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/serve.py#L740-L892),
the [MCP tool registration](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/serve.py#L1097-L1233),
and [reverse-impact traversal](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/affected.py#L140-L197).

These focused operations are more useful and auditable than asking an agent to
load a complete graph report or entire vault into context.

#### 3. Replace-by-Source Incremental Updates

Graphify does not continually union new extraction results into an aging graph.
When a source changes, its previous contribution is replaced; deleted sources
are pruned; and successful chunks can be checkpointed. The implementation
intends omitted or failed semantic inputs to remain eligible for retry. A
subsequent, now-closed
[retry-coverage issue #1948](https://github.com/Graphify-Labs/graphify/issues/1948)
demonstrated that stale manifest state could still mask a promised retry in the
inspected `0.9.17` generation. Folio should therefore require its own retry
fixture rather than treating recovery intent as proof. See the
[replace-and-prune implementation](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/build.py#L968-L1068).

This is the right correctness model if Folio later persists a projection. P0
should instead rebuild cleanly in memory on every invocation and measure its
cost. Incremental state is warranted only if that measurement shows a user-
visible latency problem.

#### 4. Provenance and Uncertainty as Graph Data

Graphify's documented graph format includes `source_file`, confidence, and
inference metadata, while its query renderer can display both `source_file` and
`source_location` when present. See
[`docs/how-it-works.md`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/docs/how-it-works.md#L83-L101)
and the [query renderer](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/serve.py#L796-L858).

Folio should adopt the general principle but preserve more dimensions. Edge
origin, confidence, authority, review status, trust status, producer, proposal
lifecycle, and canonicality answer different questions and should not be
compressed into one confidence label.

#### 5. Learning Kept Separate From Structural Truth

Graphify records outcomes such as useful, dead-end, and corrected and applies a
time-decayed overlay at read time rather than rewriting the structural graph.
See the [`reflect` overlay boundary](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/reflect.py#L613-L619).

This matches Folio's existing rejection-memory principle. If Folio later learns
from search or synthesis outcomes, that learning should remain derived,
inspectable, removable, and separate from evidence authority.

#### 6. Concrete Untrusted-Input Boundaries

Graphify documents defenses for path traversal, SSRF, symlinks, oversized
inputs, XSS, and prompt injection. The semantic path uses corpus containment,
source hashes, bounded responses, and prompt-delimiter neutralization. See the
[`SECURITY.md` threat model](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/SECURITY.md#L23-L48).

Folio should standardize the same untrusted-source wrapper across conversion,
ingest, enrich, provenance, digest, search, and synthesis. This reduces prompt
injection risk but does not eliminate it; trust gating and human review remain
necessary.

## Folio's Existing Advantages

Folio should not interpret Graphify's richer query UX as evidence that Folio's
governance architecture is missing. Folio already establishes several stronger
invariants:

1. [Frontmatter is the single source of truth](../architecture/Folio_Ontology_Architecture.md#26-frontmatter-as-source-of-truth)
   for structured metadata and relationships.
2. [Latent discovery, proposals, and canonical graph state](../architecture/Folio_Ontology_Architecture.md#28-latent-discovery-vs-canonical-graph-state)
   are separate layers.
3. [Authority, curation, and review status](../architecture/Folio_Ontology_Architecture.md#25-authority-tiers)
   remain orthogonal.
4. Machine suggestions use a
   [shared proposal contract](../specs/tier4_discovery_proposal_layer_spec.md#5-proposal-object-contract),
   explicit lifecycle, rejection memory, trust gating, and human promotion.
5. Derived indexes are allowed only when they are rebuildable from managed
   content and canonical metadata.

The current product gap is narrower:

- `folio graph` is primarily a graph-health and proposal-diagnostic surface.
- `folio search` performs normalized substring matching over queued
  relationship proposals rather than full-library retrieval.
- `folio synthesize` reports structurally on queued proposals rather than
  producing source-grounded cross-asset synthesis.

The missing capability is therefore a reusable read projection and query layer,
not a replacement ontology or graph authority.

## Roadmap Reconciliation

The recommendation must fit Folio's existing roadmap rather than create a
parallel graph product.

| Existing commitment or constraint | Consequence for this recommendation |
|---|---|
| [FR-805: Org Traversal Queries](../product/02_Product_Requirements_Document.md#fr-805-org-traversal-queries) requires hierarchy-aware entity traversal, active-engagement scope, flagged-input exclusion, and disclosure | A document-only P0 can validate graph mechanics but does **not** fulfill FR-805. The active-engagement resolver is a P0 prerequisite; entity traversal waits for a canonical document-to-entity relationship contract. |
| [FR-806: Semantic Search](../product/02_Product_Requirements_Document.md#fr-806-semantic-search) already assigns discovery retrieval to `folio search <query>` | Do not add `folio graph query` in the pilot. If graph expansion later improves retrieval, it should remain an implementation detail or explicit mode of `folio search`. |
| [FR-808: Graph-Friendly Navigation](../product/02_Product_Requirements_Document.md#fr-808-graph-friendly-navigation) prefers stable links, entity stubs, Maps of Content, and digest relations before a custom graph subsystem | Build from frontmatter and registries, keep the projection disposable, and require no graph service or database. |
| [F-406/F-407 prioritization](../product/06_Prioritization_Matrix.md#effort-vs-value-plot) says not to invest in org traversal or semantic search until real queries demand it | Put a scenario-based demand gate before implementation. Architectural interest alone is not sufficient evidence. |
| The [Tier 4 proposal contract](../specs/tier4_discovery_proposal_layer_spec.md#5-proposal-object-contract) governs machine-generated relationships | Keep proposals out of P0. A proposal overlay or structured-evidence migration requires an explicit parent-spec revision rather than a graph-local schema decision. |

## Recommended P0 Architecture

```mermaid
flowchart LR
    A["Canonical document frontmatter"] --> B["Clean in-memory directed projection"]
    S["Active-engagement resolver"] --> B
    B --> D["graph explain"]
    B --> E["directed graph path"]
    B --> F["bounded graph affected"]
    R["Entity registry"] -. "blocked: document-to-entity contract" .-> B
    Q["folio search"] -. "later retrieval integration under FR-806" .-> B
```

### Projection Boundary: Documents Only

The first implementation should be an internal, in-memory
`CanonicalGraphProjection` or equivalent abstraction. The name is illustrative;
the report does not prescribe a public Python API. P0 builds from canonical
document frontmatter on every invocation and does not write a graph artifact.

Minimum node attributes:

- immutable Folio document ID
- title, path, document type, and subtype
- client and engagement scope
- authority, curation level, review status, and extraction confidence
- tags
- source fingerprint used for deterministic diagnostics

Minimum edge attributes:

- source document ID, target document ID, and typed relationship
- stored direction
- canonical origin class
- source document path and frontmatter field
- trust posture inherited from the source and target documents

The representation must support multiple typed and reciprocal edges between the
same pair of nodes. An adjacency structure keyed by source, target, and relation
is sufficient; a graph database is not required.

P0 intentionally excludes entity nodes and entity identity from node
attributes. Folio has a canonical entity registry, but it does not yet have one
specified canonical mechanism for document-to-entity mention edges. Before
claiming FR-805 support, the product must choose among at least three options:

1. parse the body-level `Entities Mentioned` convention,
2. promote document-to-entity mentions into frontmatter, or
3. extend `entities.json` with document-membership references.

That choice affects write authority, provenance, stale handling, and migration,
so it is a product-contract decision rather than an implementation detail.

### Canonical Edge Classes Must Remain Visible

All P0 edges come from canonical document state, but they are not operationally
identical. The projection should classify at least:

1. **Human-authored relations** written directly in frontmatter.
2. **Proposal-flow promotions** accepted through Folio's governed review path
   and then written to canonical frontmatter.
3. **Digest aggregation relations** written by `folio digest`, including
   `draws_from` edges on documents marked `review_status: flagged` (see
   [`digest.py`](../../folio/digest.py#L1095-L1112)).
4. **Legacy or external-workflow relations** already present in canonical
   frontmatter without a proposal-flow receipt.

Where current frontmatter does not retain writer provenance, the projection
must label the origin `legacy_or_unattributed` rather than guessing whether a
human or proposal flow created it. A finer distinction requires a separate
canonical provenance change.

`explain` should show every canonical class with a badge or warning. `path` and
`affected` should exclude flagged non-seed documents and digest aggregation
edges as transit by default, then disclose how many nodes or edges were
excluded. This prevents a high-fan-out digest from becoming a misleading
dependency bridge while preserving the operator's ability to inspect canonical
state. An exact flagged seed may be explained, but it must be visibly flagged;
including flagged transit requires an explicit override.

### Initial Command Contract

#### `folio graph explain <id-or-title>`

Return document metadata, incoming and outgoing canonical relations, source
paths, authority, trust posture, canonical edge class, and exclusion warnings.
Exact IDs win. A title must resolve uniquely; ambiguity returns candidates and
the command refuses to guess.

#### `folio graph path <a> <b>`

Return directed paths only. Each hop includes stored direction, relation type,
canonical edge class, source provenance, and trust posture. An exploratory
any-direction mode may be considered later, but it must not be presented as a
dependency or causal chain.

#### `folio graph affected <id>`

Reverse traversal is relation-aware. The P0 default includes only relations
with explicit downstream semantics, initially `depends_on` and `draws_from`;
`impacts`, `supersedes`, and `relates_to` are not folded into one universal
blast-radius rule. The output includes one representative path per result and
an alternate-path count rather than emitting every combinatorial path.

The command contract must be bounded and explicit:

- default depth: 3; hard maximum: 8
- default result cap: 50; hard maximum: 500
- deterministic human-output budget: 12,000 characters before a truncation
  footer; JSON remains capped by result count
- seed nodes are exempt from hub suppression, but high-fan-out non-seed nodes
  stop traversal and are reported as suppressed transit
- every truncation reports the applied depth, result, hub, trust, and output
  bounds
- cycles are detected and surfaced; `supersedes` cycles are a graph-health
  error even though `supersedes` is not a default impact relation

The exact initial limits should be confirmed against the pre-P0 scenario set,
then frozen in command help and tests. P0 should not copy Graphify's percentile
hub threshold blindly; it should derive a Folio-specific high-fan-out threshold
from the approved corpus and test that legitimate seeds remain usable.

### Scope Is a Prerequisite, Not a Filter Added Later

FR-805 requires the first traversal surface to default to the active engagement,
but the relevant Folio command paths are currently library-wide. P0 therefore
needs one shared active-engagement resolver before any traversal command ships.
The current graph and search reads begin from the library registry rather than
an active-engagement contract (see [`graph.py`](../../folio/graph.py#L154-L166)
and [`search.py`](../../folio/search.py#L128-L129)).
It must:

- resolve exactly one active engagement or fail with an actionable message,
- include only documents in that engagement by default,
- require an explicit authorized option for cross-engagement traversal,
- report excluded cross-engagement and flagged-document counts, and
- apply the same scope result to human and JSON output.

### JSON Must Extend the Existing CLI Envelope Regime

`folio synthesize` and `folio search` already emit deterministic JSON envelopes
at schema versions `1.0` and `1.1`. Graph commands should reuse the same ordering,
scope, exclusion-summary, error, and additive-version conventions rather than
inventing a separate agent protocol. A breaking shared-envelope change requires
the normal major schema bump; command-specific additive fields remain documented
under the compatible envelope rules.

## Delivery Sequence and Decision Gates

### Pre-P0: Prove Demand With Gold Scenarios

Before implementation, capture 10–15 representative scenarios from a sanitized
or explicitly approved retained corpus. Include direct explanation, directed
path, and change-impact questions; define the expected seed resolution, allowed
edge types, result set, path, engagement scope, and trust exclusions for each.

The demand gate passes only if the set contains recurring, decision-relevant
questions that are materially awkward or error-prone in current Obsidian, CLI,
and text-search workflows. This is the evidence required by the F-406/F-407
prioritization warning. Operator timing may be recorded in a short task diary,
but it is supporting qualitative evidence rather than the headline metric.

### P0: Clean, Auditable Document Traversal

1. Add the active-engagement resolver and scope contract.
2. Define a directed multi-edge document projection over canonical frontmatter.
3. Rebuild it cleanly in memory for every command invocation.
4. Implement `explain`, directed `path`, and bounded relation-aware `affected`.
5. Add edge-class disclosure, trust/scope exclusions, hub suppression, cycle
   detection, ambiguity refusal, and deterministic shared-envelope JSON.
6. Measure clean-build latency, document/edge counts, and peak memory without
   adding a cache.

### P1: Extend Only the Proven Jobs

After P0 passes its evaluation gate:

- add change-set and stale-document seed modes such as
  `folio graph affected --changes <ref>` and `folio graph affected --stale`
- resolve and implement the document-to-entity contract before claiming FR-805
  org traversal
- test graph expansion as a transparent retrieval stage inside `folio search`
  under FR-806; do not introduce `folio graph query`
- let synthesis consume selected, cited neighborhoods only if the evaluation
  shows a source-verification benefit

Graphify's issue history includes a natural-language query failure caused by
seed selection ([#1900](https://github.com/Graphify-Labs/graphify/issues/1900)),
which reinforces the separation between deterministic traversal and discovery
retrieval.

### Conditional Persistence: Only If Clean Builds Are Too Slow

If measured P0 latency exceeds the agreed interactive budget on the approved
corpus, add persistence as a separate phase with:

- replace-by-source updates
- deletion and exclusion pruning
- a complete source manifest
- atomic writes
- cache-key and path portability
- retry coverage for failed or omitted inputs
- incremental-versus-clean equivalence
- fresh-clone reconstruction tests

Graphify's inspected `0.9.17` checkout already fixes the four recent provenance,
manifest, stale-exclusion, and export-pruning issues below; its changelog labels
that version unreleased. They are useful regression fixtures, not evidence that
the inspected code still has those defects:

- out-of-scope `source_file` attribution
  ([#1895](https://github.com/Graphify-Labs/graphify/issues/1895))
- removed nodes surviving in an export
  ([#1896](https://github.com/Graphify-Labs/graphify/issues/1896))
- incomplete processed-source manifests
  ([#1897](https://github.com/Graphify-Labs/graphify/issues/1897))
- newly ignored content surviving in stale graph state
  ([#1909](https://github.com/Graphify-Labs/graphify/issues/1909))

The corresponding fixes are summarized in the inspected
[`CHANGELOG`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/CHANGELOG.md#L21-L31).

### P2: Discovery and Agent Integration

Only after the earlier gates demonstrate value:

- community and Map-of-Content proposals
- type- and relation-aware centrality experiments
- useful/dead-end/corrected outcome overlays
- MCP or agent-tool packaging
- HTML or GraphML exports

## Proposal and Structured-Evidence Boundary

P0 must not add a proposal overlay. The current runtime stores proposal signals
as `list[str]` in
[`enrich_data.py`](../../folio/pipeline/enrich_data.py#L79) and exposes
`evidence_bundle: list[str]` through
[`search.py`](../../folio/search.py#L66) and
[`synthesize.py`](../../folio/synthesize.py#L51). Search also matches a fixed set
of six proposal fields rather than a structured evidence object
([`search.py`](../../folio/search.py#L36-L42)).

Replacing those strings with locator objects would be a breaking contract
change. It requires:

1. revision of the parent Tier 4 §5 proposal contract,
2. migration rules for stored proposals and rejection fingerprints,
3. coordinated changes to `graph doctor`, `synthesize`, and `search`,
4. a major JSON schema-version decision where existing consumers cannot remain
   compatible, and
5. fixtures proving evidence locators survive source changes and remain
   portable.

Only after that revision should a proposal overlay be considered, and it must
remain opt-in, noncanonical, visibly distinct, and incapable of acting as
canonical transit by default.

## Acceptance Gates

### P0 Headline Gates

P0 ships only when all three headline thresholds pass on the frozen 10–15-case
gold set:

1. **Scope and identity invariants: 100%.** Exact ID resolution, ambiguity
   refusal, active-engagement defaults, and zero flagged or cross-engagement
   leakage must pass every applicable case in CI.
2. **Traversal correctness: at least 90%.** Canonical directed-path and affected
   results must match the gold relation rules and expected result sets in at
   least 90% of applicable cases, with no incorrect causal direction presented.
3. **Explanation completeness: 100%.** Every emitted node and edge must include
   its canonical source, edge class, direction, trust posture, and applied
   exclusion or truncation disclosures.

### P0 Structural and Operational Gates

- identical canonical input produces identical topology and stable output
  ordering
- reciprocal and differently typed edges between the same documents remain
  distinct
- no proposal store or semantic inference is read by the P0 projection
- hub suppression never removes an exact seed and always discloses stopped
  transit
- bounded output respects depth, result, and output limits and reports every
  truncation
- cycles terminate safely; invalid `supersedes` cycles fail graph health
- malformed IDs, missing targets, and out-of-scope paths are errors or explicit
  diagnostics, never silently normalized into plausible data
- JSON uses the existing Folio envelope conventions and matches human-output
  scope and exclusion semantics
- clean-build time and peak memory are recorded for the approved corpus so the
  persistence decision is evidence-based

If persistence is later approved, the replace, prune, manifest, atomicity,
portability, retry, equivalence, and fresh-clone gates become mandatory for that
phase. They are not P0 gates for an in-memory clean build.

Graphify's benchmark method offers useful techniques for future retrieval
evaluation: one harness and reader baseline, atomic facts with partial credit,
quote-citing judges, and a temporal suite. See
[`BENCHMARKS.md`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/BENCHMARKS.md#L51-L117).
P0 traversal is deterministic, so it does not require an LLM judge; exact gold
paths, sets, provenance, and exclusions are stronger oracles.

## What Folio Should Not Copy

### A Simple Undirected Graph

Graphify's default `nx.Graph` cannot faithfully preserve every direction,
parallel relation, or reciprocal edge. Its code contains migration groundwork
for a future `MultiDiGraph` mode. See
[`multigraph_compat.py`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/multigraph_compat.py#L1-L9).

Folio's `depends_on`, `draws_from`, `impacts`, and `supersedes` semantics make
direction a correctness requirement, not a rendering preference.

### Generated Graph State as Canonical Truth

Do not commit a generated graph as Folio's canonical relationship store.
Graphify documents a Git merge driver that union-merges generated graph files
after hook installation
([`README`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/README.md#L428-L428));
that is appropriate evidence for Graphify's generated-artifact workflow, not a
fit for Folio's frontmatter authority. Any later Folio cache must remain
disposable and rebuildable.

### Automatic Promotion of Inference

Inferred edges, topic clusters, communities, and centrality signals should
remain discoveries or proposals. They may affect ranking and review priority;
they must not write canonical graph state directly.

### Community Detection Before Coverage

Community algorithms can mostly measure missing links, administrative hubs, or
document-production patterns when the graph is sparse. Folio should first
measure canonical-link coverage and compare any community output against simple
client, engagement, type, and tag groupings.

### Broad Integration Surface Before Product Proof

Graphify supports a large matrix of languages, providers, databases, document
formats, media processors, exporters, servers, and agent platforms. Folio
should not copy this breadth before proving that the core queries reduce real
consulting effort. Each additional provider or host expands privacy,
supply-chain, release, and validation obligations.

### Installer-Owned Hooks or Instruction Rewrites

Do not make graph querying mandatory for agents until freshness, project
membership, coverage, and recall are proven. Graphify's explicit installer can
write `.codex/hooks.json` and an `AGENTS.md` section
([`install.py`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/install.py#L1306-L1385)).
If Folio later offers equivalent integration, it should require deliberate
operator action, preview its diff, and generate from one reviewed instruction
source without overwriting Ontos or llm-dev ownership boundaries.

### Unbounded Impact Output

Graphify's reverse-impact traversal accepts relation and depth filters but does
not apply a result cap or output budget, and its formatter does not preserve a
representative path per result. See
[`affected.py`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/affected.py#L140-L227).
Folio should adopt the useful reverse-traversal job while adding explicit
bounds, path evidence, and truncation disclosure from the start.

### Raw Query Logging and Cross-Client Defaults

Consulting questions can themselves contain confidential client information.
Graphify corrected its query log to be opt-in in #1797; the inspected code does
nothing unless an enable flag or path is configured. See
[`querylog.py`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/querylog.py#L15-L31).
Folio should preserve that opt-in posture, make provider choice explicit, and
require a deliberate authorized override for cross-client scope.

### Benchmark Claims as Adoption Evidence

Graphify's benchmarks are useful hypotheses, not proof that Folio users will
retrieve better evidence or make faster decisions. Token compression is not the
same as relevance, answer accuracy, path correctness, or reduced verification
time. Its code benchmark has a small task count and its own reproduction notes
qualify the claims; see
[`BENCHMARKS.md`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/BENCHMARKS.md#L142-L186).

## Product Opportunity: Deliverable Defensibility

The graph projection is most promising when it makes consulting deliverables
easier to defend, not merely easier to browse. Three concise hypotheses deserve
separate product validation:

1. **`folio ready`:** a trust-closure and go/no-go view that shows whether a
   deliverable's dependencies are reviewed, in scope, and source-complete.
2. **Lineage and history:** a defensible explanation of what a deliverable drew
   from, what it superseded, and which sources support each step.
3. **Change impact:** a bounded answer to which deliverables may need review
   after source, decision, or dependency changes.

These are hypotheses, not commitments in the graph pilot. The gold scenarios
should reveal whether they represent recurring work and whether canonical
relations have enough coverage to support them safely.

## Limitations and Open Questions

- The review is source-based at one pinned Graphify commit; the upstream suite
  was not rerun and the inspected changelog marks `0.9.17` unreleased.
- Folio's canonical relation coverage has not yet been measured on an approved
  real engagement, so usefulness remains a hypothesis.
- The active-engagement resolver, document-to-entity contract, and relation-
  specific impact semantics need explicit product decisions.
- The initial bounds proposed here are testable defaults, not empirically tuned
  constants; the pre-P0 corpus may justify tightening them.
- No conclusion about semantic retrieval quality follows from deterministic
  traversal results. That question remains under FR-806 and requires a separate
  retrieval evaluation.

## Decision

1. **Do not adopt Graphify as a Folio dependency or canonical graph backend.**
2. **Do adopt its read-model lesson:** a compact directed projection can make
   canonical Folio relationships more explainable and operational.
3. **Require the demand gate first:** freeze 10–15 representative scenarios
   before approving implementation.
4. **If the gate passes, pilot only the document slice:** a clean in-memory
   projection plus `explain`, directed `path`, and bounded relation-aware
   `affected`.
5. **Preserve existing product boundaries:** no P0 proposal overlay, no
   `folio graph query`, no claim of FR-805 entity traversal, and no persistent
   cache without measured latency evidence.
6. **Expand only through explicit contracts and gates:** entity traversal,
   structured evidence, search integration, change-set modes, communities,
   agent tools, and persistence each require their own evidence and migration
   decisions.

The central lesson is straightforward: Graphify is a strong reference for how
to **read** a graph. Folio should continue to define how trusted knowledge is
**written**, and should invest in traversal only when real engagement questions
prove the need.
