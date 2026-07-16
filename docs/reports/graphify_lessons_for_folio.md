---
id: graphify_lessons_for_folio
type: report
status: complete
created: 2026-07-16
updated: 2026-07-16
depends_on:
  - folio_ontology_architecture
  - doc_04_implementation_roadmap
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

The recommended direction is therefore:

> Build a small, directed, rebuildable graph projection over Folio's existing
> canonical state, then expose auditable `explain`, `path`, `affected`, and
> bounded `query` operations. Keep proposals as an explicit noncanonical
> overlay and evaluate the slice against real consulting questions before
> adding communities, agent hooks, or persistent graph infrastructure.

This is an architectural recommendation, not a commitment to a release or a
specific graph library.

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

## Comparative Assessment

| Area | Graphify | Folio today | Lesson |
|---|---|---|---|
| Canonical graph state | Persisted node-link graph is the operational source for queries and exports | Frontmatter and registries are canonical | Keep Folio's canonical model; derive the query graph |
| Extraction | Deterministic AST extraction for code; semantic extraction for documents and media | Deterministic metadata plus governed LLM extraction | Continue deterministic-first processing and route probabilistic output through proposals |
| Read experience | Query, explain, path, community, neighborhood, and reverse impact | Graph health, proposal search, and structural proposal synthesis | This is the largest transferable product opportunity |
| Governance | Source location, confidence, inference labels, and derived feedback | Authority, curation, review status, trust gates, lifecycle, and rejection memory | Do not flatten Folio's richer trust model |
| Incremental updates | Hashing, per-source replacement, deletion pruning, checkpointing, retry | Existing fingerprints and pipeline caches, but no general traversable projection | Use Graphify's update invariants for the derived projection |
| Deployment breadth | Many languages, providers, stores, exporters, servers, and agent platforms | Intentionally narrow, portable Markdown product | Prove the core query value before expanding integration surface |

### Where Graphify Is Strongest

#### 1. Deterministic Structure Before Semantic Inference

Graphify extracts code structure locally with tree-sitter and reserves semantic
processing for content that requires it. This is a sound separation of concerns:
deterministic relationships are reproducible and cheap, while inferred
relationships remain identifiable as probabilistic output. See the
[`README` pipeline overview](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/README.md#L25-L29)
and the [per-file extraction path](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/extract.py#L4138-L4250).

For Folio, the equivalent is not AST parsing. It is deterministic projection of
document IDs, frontmatter relations, entity-registry identities, engagement
scope, trust metadata, and source paths before any semantic retrieval or
relationship inference occurs.

#### 2. Query Primitives Designed for Agents

Graphify's strongest product idea is not graph generation; it is the query
surface built on top. It supports bounded graph retrieval, node explanation,
shortest paths, neighborhoods, community lookup, statistics, and reverse-impact
analysis through both CLI and MCP. Search suppresses hubs, limits traversal,
applies context filters, and renders within a token budget. See the
[query and traversal implementation](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/serve.py#L740-L892)
and [reverse-impact traversal](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/affected.py#L140-L197).

These focused operations are more useful and auditable than asking an agent to
load a complete graph report or entire vault into context.

#### 3. Replace-by-Source Incremental Updates

Graphify does not continually union new extraction results into an aging graph.
When a source changes, its previous contribution is replaced; deleted sources
are pruned; successful chunks can be checkpointed; and failed semantic inputs
remain eligible for retry. See the
[incremental update implementation](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/build.py#L968-L1043).

This is the right correctness model for a Folio graph projection. A clean
rebuild should remain the oracle, but ordinary updates should be proportional
to the changed source set.

#### 4. Provenance and Uncertainty as Graph Data

Graphify records source file and location on nodes and edges and distinguishes
extracted, inferred, and ambiguous relationships. Its graph format is described
in [`docs/how-it-works.md`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/docs/how-it-works.md#L83-L101).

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

## Recommended Architecture

```mermaid
flowchart LR
    A["Frontmatter + registries<br/>canonical state"] --> B["Canonical graph projection<br/>derived and rebuildable"]
    C["Proposal store<br/>noncanonical"] -. "explicit opt-in overlay" .-> B
    B --> D["explain"]
    B --> E["directed path"]
    B --> F["relation-aware affected"]
    B --> G["bounded query"]
    B --> H["search and synthesis context"]
```

### Projection Model

The first implementation should be an internal, in-memory
`CanonicalGraphProjection` or equivalent abstraction. The name is illustrative;
the report does not prescribe a public Python API.

Minimum node attributes:

- immutable Folio ID
- title, path, document type, and subtype
- client and engagement scope
- authority, curation level, review status, and extraction confidence
- tags and entity identity where applicable
- source and projection fingerprints

Minimum edge attributes:

- source ID, target ID, and typed relationship
- stored direction
- canonical versus proposal state
- derivation origin: canonical frontmatter, deterministic extraction, or
  semantic inference
- source locator and evidence fingerprint
- trust posture and proposal metadata when the overlay is enabled

The representation must support multiple typed and reciprocal edges between the
same pair of nodes. An adjacency structure keyed by source, target, and relation
is sufficient for the pilot; a graph database is not required.

### Initial Query Surfaces

#### `folio graph explain <id-or-title>`

Return node metadata, incoming and outgoing canonical relations, source paths,
authority, trust posture, and any explicit proposal overlay. Exact IDs should
win. A title must resolve uniquely; ambiguity should return candidates rather
than silently selecting one.

#### `folio graph path <a> <b>`

Return each hop with stored direction, relation type, source provenance, and
trust posture. An exploratory any-direction mode may be useful, but must be
clearly labeled and must not be presented as a dependency or causal chain.

#### `folio graph affected <id>`

Reverse traversal must be relation-aware. The initial default should include
only relations whose impact semantics are clear, such as `depends_on` and
`draws_from`. `impacts`, `supersedes`, and `relates_to` should not be folded into
one universal blast-radius rule. Every result should include its complete path,
not only its depth.

#### `folio graph query <terms>`

The first version should be described as metadata-seeded bounded graph
retrieval, not semantic question answering. Seed resolution can use exact IDs,
unique titles, tags, client, and engagement; traversal should be bounded by
depth, result count, and output budget.

Queued proposals should be excluded by default and available only through an
explicit `--include-proposals` overlay. Flagged and unknown-trust inputs should
remain excluded by default with disclosure counts.

## Delivery Sequence

### P0: Projection and Auditable Traversal

1. Define the internal node and multi-edge contract.
2. Build the projection from canonical frontmatter and registries.
3. Add explicit proposal-overlay support.
4. Implement `explain`, directed `path`, and relation-aware `affected`.
5. Add deterministic JSON envelopes suitable for future agent tooling.

### P1: Retrieval and Structured Evidence

1. Replace free-form proposal signal strings with structured evidence locators:
   document ID, page or text span, excerpt hash, extraction method, model, and
   producer version.
2. Add full-corpus lexical or semantic seed retrieval.
3. Use graph expansion and transparent reranking after seed retrieval.
4. Let synthesis consume selected, cited graph neighborhoods rather than an
   undifferentiated corpus.

Graph traversal should complement semantic search, not replace it. Graphify's
own issue history includes a natural-language query failure caused by seed
selection ([issue #1900](https://github.com/Graphify-Labs/graphify/issues/1900)),
which is a useful warning against treating graph traversal as semantic recall.

### P2: Discovery and Agent Integration

Only after P0 and P1 demonstrate value:

- community and Map-of-Content proposals
- type- and relation-aware centrality experiments
- useful/dead-end/corrected outcome overlays
- MCP or agent-tool packaging
- HTML or GraphML exports
- optional persistent indexing when corpus scale justifies it

## Acceptance Gates

The P0 slice should not ship unless all of the following hold:

1. **Deterministic rebuild:** identical canonical input produces an identical
   projection and stable ordering.
2. **Replace by source:** changing a document removes its prior contribution
   before adding the new one.
3. **Deletion pruning:** deleted documents and their derived edges disappear.
4. **Directed multi-edge preservation:** reciprocal and differently typed
   relations between the same nodes remain distinct.
5. **Proposal isolation:** no queued or inferred proposal appears canonical
   before human confirmation.
6. **Trust-safe defaults:** flagged and unknown-trust inputs are excluded unless
   explicitly requested, with exclusion counts disclosed.
7. **Engagement-safe defaults:** queries default to the active engagement;
   cross-engagement traversal requires an explicit override.
8. **Evidence completeness:** every emitted edge has a canonical source locator
   or a structured proposal evidence bundle.
9. **Failure visibility:** malformed or out-of-scope provenance is quarantined
   rather than silently sanitized into plausible graph data.
10. **Atomic persistence:** if a projection is persisted, readers never observe
    a partial write.
11. **Complete manifest:** every in-scope source is recorded as successful,
    empty, excluded, or failed; the manifest is not limited to problem files.
12. **Clean rebuild equivalence:** incremental output matches a clean rebuild.

Several recent Graphify issues are directly reusable as regression-test ideas:

- fabricated or out-of-scope `source_file` provenance
  ([#1895](https://github.com/Graphify-Labs/graphify/issues/1895))
- removed nodes surviving in an export
  ([#1896](https://github.com/Graphify-Labs/graphify/issues/1896))
- manifests recording only zero-node files rather than the processed corpus
  ([#1897](https://github.com/Graphify-Labs/graphify/issues/1897))
- ignored content reappearing from stale cache state
  ([#1909](https://github.com/Graphify-Labs/graphify/issues/1909))

## What Folio Should Not Copy

### A Simple Undirected Graph

Graphify's default `nx.Graph` cannot faithfully preserve every direction,
parallel relation, or reciprocal edge. Its code contains migration groundwork
for a future `MultiDiGraph` mode. See
[`multigraph_compat.py`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/graphify/multigraph_compat.py#L1-L9).

Folio's `depends_on`, `draws_from`, `impacts`, and `supersedes` semantics make
direction a correctness requirement, not a rendering preference.

### Generated Graph State as Canonical Truth

Do not commit a generated graph as Folio's canonical relationship store or use
a union merge strategy to reconcile generated graph files. A graph projection
may be cached, shared, or exported, but must remain disposable and rebuildable.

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

### Mandatory Hooks or Instruction Rewrites

Do not make graph querying mandatory for agents until freshness, project
membership, coverage, and recall are proven. Do not allow an installer to
silently rewrite `AGENTS.md`, Ontos instructions, llm-dev instructions, or Git
hooks. Agent integration should be generated from one reviewed source and
installed only through explicit operator action.

### Raw Query Logging and Cross-Client Defaults

Consulting questions can themselves contain confidential client information.
Raw query logging should be off by default, provider choice should be explicit,
and a global cross-client graph should require a deliberate, authorized scope
override.

### Benchmark Claims as Adoption Evidence

Graphify's benchmarks are useful hypotheses, not proof that Folio users will
retrieve better evidence or make faster decisions. Token compression is not the
same as relevance, answer accuracy, path correctness, or reduced verification
time. See Graphify's own [`BENCHMARKS.md`](https://github.com/Graphify-Labs/graphify/blob/cb96bdaa0c367bec8d5c5aee5d7c9ebb727e9780/BENCHMARKS.md).

## Evaluation Plan

Evaluate the proposed projection against 30–50 representative consulting
questions from a sanitized or approved retained corpus. Establish gold
documents, canonical edges, and paths before running the queries.

Primary measures:

- exact and unique seed-resolution accuracy
- document recall@k and precision@k
- canonical path validity
- affected-set precision and recall
- zero flagged-input leakage under default settings
- zero cross-engagement leakage under default settings
- ambiguity refusal versus silent incorrect resolution
- source-citation completeness
- incremental versus clean-rebuild equivalence
- human task-completion and source-verification time versus current Obsidian,
  CLI, and text-search workflows

Secondary measures:

- query latency
- projection rebuild and incremental-update time
- output size and token use
- proposal acceptance and rejection rates
- stale-edge and dangling-edge rates

The pilot succeeds only if it improves retrieval or impact-analysis outcomes
without weakening Folio's trust and scope defaults.

## Decision

1. **Do not adopt Graphify as a Folio dependency or canonical graph backend.**
2. **Do adopt its read-model lesson:** a compact, rebuildable graph projection
   can make Folio substantially more navigable for humans and agents.
3. **Pilot the smallest valuable slice:** canonical projection plus `explain`,
   directed `path`, and relation-aware `affected`.
4. **Preserve Folio's governance advantage:** proposals, trust gates, human
   promotion, authority, and frontmatter canonicality remain unchanged.
5. **Require representative evidence before expansion:** full-library semantic
   retrieval, communities, feedback learning, agent hooks, and persistent graph
   infrastructure follow only after the pilot passes its acceptance gates.

The central lesson is straightforward: Graphify is a strong reference for how
to **read** a graph. Folio should continue to define how trusted knowledge is
**written**.
