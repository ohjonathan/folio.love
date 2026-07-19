# Pre-A proposal review — folio-relation-capture-operations

**Phase:** -A.proposal
**Deliverable:** folio-relation-capture-operations
**Date:** 2026-07-19
**Disposition:** GO (product-owner authorized; not a new demand gate)

## Product-owner authorization

Implementation of this slice is **explicitly authorized** by the product owner.
This is **not** a product-discovery exercise. Per the controlling orchestration
prompt (2026-07-19):

- No interviews, operator-question collection, demand validation, or GO/NO-GO
  gate is to be run. The product owner has **accepted the previously documented
  demand uncertainty** and directed the team to build the aligned,
  Graphify-derived functionality.
- Issue #92 is **already closed as superseded** and must not be reopened.

This artifact therefore records the existing authorization; it does not
re-adjudicate demand.

## Problem statement

Folio's canonical dependency relations `depends_on` / `draws_from` are the
backbone of the document graph, but no direct operator path authors them today:

- `folio links` reviews/confirms machine proposals only (no authoring
  subcommand).
- `folio enrich` proposes only `supersedes` / `impacts` — never the dependency
  pair.
- `folio digest` auto-writes `draws_from` aggregation edges.
- `folio analysis init` is the only operator writer, and it is non-atomic,
  unlocked, undocumented, and its init edges are indistinguishable from legacy
  edges in the graph.

The prior Tier-4 trace (`docs/validation/tier4_relation_capture_workflow_trace_report.md`)
concluded: **"AUTHORING PATH EXISTS BUT IS NOT ADOPTED."**

## Accepted risk

Demand for graph-traversal operations over the real corpus remains
**NOT EVALUATED / uncertain** (the real corpus is a pre-curation capture vault
with ~0 dependency edges). The product owner has accepted this risk. This slice
is delivered as an aligned capability build, and its field validation is
reported strictly as workflow/behavioral validation — **not** as proof of
product demand, broad semantic accuracy, or production readiness.

## Scope disposition

In scope: operator authoring commands, managed `deliverable init`, `analysis
init` hardening, truthful `operator_authored` provenance + graph origin class
(schema 1.0->1.1 documented extension), disposable-corpus field validation,
docs, and one draft PR.

Explicit non-goals: automatic LLM inference of `depends_on`/`draws_from`;
persistent graph DB/cache/index/sidecar; MCP graph mutation; corpus backfill;
cross-client traversal/authoring; fuzzy-title mutation; corpus publication;
demand gates; version bump; tag/release/PyPI; release-workflow changes;
unrelated refactors.

## Proceed condition

Proceed to Phase A (spec authoring) under the spec-first sequencing declared in
the manifest.
