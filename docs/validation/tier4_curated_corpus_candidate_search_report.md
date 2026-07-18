---
id: tier4_curated_corpus_candidate_search_report
title: "Tier 4 Curated-Corpus Candidate Search — Report"
type: validation_report
status: complete
created: 2026-07-18
review_status: clean
depends_on:
  - tier4_real_corpus_graph_traversal_report
  - graphify_lessons_for_folio
---

# Tier 4 Curated-Corpus Candidate Search — Report

## Purpose and decision boundary

This is a **privacy-preserving, metadata-first discovery** run whose only goal is
to determine whether a **more representative curated Folio corpus** — one with
real Space-document dependency topology (`depends_on`/`draws_from`) able to
exercise the central PR #90 scenarios — exists under the approved search root. It
is **not** a demand validation and **not** an authorization. **No graph
specification or runtime behaviour is written or implied.** The demand verdict
remains **`NOT EVALUATED`**.

Finding a graph-rich corpus would *not* by itself justify a `GO`: a future
validation would still require 10–15 attributable recurring operator questions
and appropriate authorization.

## Approved search scope

- Search root (`$SEARCH_ROOT`): the approved `dev` directory (redacted).
- Read-only inspection of directory names, repository structure, and Markdown
  frontmatter only. **No document bodies were read during discovery.**
- The local `folio.love` repository (`$FOLIO_ROOT`) for governing specs.
- Excluded: `.git`, `node_modules`, virtual envs, build/dist, caches,
  `site-packages`, `__pycache__`, `.ontos`, and obvious synthetic fixtures.
- No external models, subagents, MCP connectors, web services, or network calls
  were used on corpus content. No timestamps or contents were modified.

## Privacy methodology

Candidates are referenced only by stable aliases **`CAND-00` … `CAND-05`**
(`CAND-00` = the previously-inspected Stanza baseline). The alias→path map was
written only to a temporary file **outside git** and **deleted and verified**
before completion (see session log). No client/engagement names, real document
titles, canonical IDs, paths, excerpts, or PII appear in this artifact — only
sanitized aggregate counts. Per-candidate aggregates were computed by a
read-only, standard-library-only profiler.

## Aggregate search coverage

- `dev` top-level entries: **16**.
- Folio-vault marker files found (`folio.yaml`, `library/registry.json`): **14**.
- Distinct vault roots after nesting de-duplication: **6** (2 nested markers
  dropped).
- Candidates profiled: **5** (`CAND-01`…`CAND-05`) + `CAND-00` baseline.
- Documents scanned across candidates: ~10,400 markdown files; 0 read errors.

## Candidate comparison (aliases only)

| Alias | md files | unique nodes | eng | clients | **dep edges** | impacts | supersedes | digests | multi-hop path | reverse/affected | max dependents | dup ids | review_status (elig) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CAND-00 (baseline) | 578 | 575 | 2 | 5 | **0** | 10 | 1 | 0 | ✗ | ✗ | 0 | 1 | 145 (117 flg / 28 cln) |
| CAND-01 | 7740 | 6919 | 10 | 6 | **0** | 0 | 6 | 0 | ✗ | ✗ | 0 | 149 | 796 (759 flg / 37 cln) |
| CAND-02 | 1764 | 1706 | 1 | 2 | **0** | 0 | 0 | 0 | ✗ | ✗ | 0 | 24 | 166 (157 flg / 9 cln) |
| CAND-03 | 115 | 115 | 1 | 2 | **0** | 8 | 1 | 0 | ✗ | ✗ | 0 | 0 | 78 (55 flg / 23 cln) |
| CAND-04 | 554 | 551 | 2 | 4 | **0** | 10 | 1 | 0 | ✗ | ✗ | 0 | 1 | 121 (96 flg / 25 cln) |
| CAND-05 | 241 | 193 | 1 | 1 | **0** | 12 | 2 | 0 | ✗ | ✗ | 0 | 0 | 34 (9 flg / 15 cln / 10 rev) |

**The single decisive column is `dep edges` = 0 for every candidate.** No vault has
any `depends_on`/`draws_from` topology, no multi-hop dependency path, no
reverse/affected traversal, no digests, and no `supersedes` chains or cycles. The
only populated relations anywhere are sparse `impacts` (Time→Space bridge, not a
dependency relation) and isolated `supersedes` edges. Document types are uniformly
capture/extraction classes (`interaction`, `diagram`, `evidence`,
`correspondence`, `entity`); the only authored/Space-type docs found anywhere are
a handful in CAND-01 (`context` 1, `maturity_framework` 1, `reference` 1, `atom`
2) and CAND-05 (`context` 1) — and even those declare **0** dependency edges.

## Qualification result for every candidate

All classifications are evidence-based; none is derived from an invented numeric
threshold (PR #90 defines none).

| Alias | Classification | Evidence |
|---|---|---|
| CAND-01 | **UNSUITABLE — PRE-CURATION** | Largest vault (6,919 nodes, 10 engagements) but 0 dependency edges; only capture/extraction + entity docs plus 5 stray authored-type docs with no relations; messy id space (149 duplicate ids). Real data. |
| CAND-02 | **UNSUITABLE — PRE-CURATION** | Pure `diagram`/`evidence` extraction (no interactions/entities), 0 dependency edges, 0 impacts, 0 supersedes. Real data. |
| CAND-03 | **UNSUITABLE — PRE-CURATION** | Small capture vault (interaction/diagram/evidence), 0 dependency edges. Real data. |
| CAND-04 | **UNSUITABLE — PRE-CURATION** | Near-identical structural twin of the Stanza baseline (219 entity / 212 diagram), 0 dependency edges. Real data. |
| CAND-05 | **UNSUITABLE — PRE-CURATION** | Small vault with some human-`reviewed` states and one `context` doc, but 0 dependency edges. Real data. |

No candidate is `QUALIFIED FOR AUTHORIZATION REVIEW` or `POTENTIALLY QUALIFIED —
EVIDENCE GAPS`. None is `SYNTHETIC` (negligible synthetic signals; these are real
client vaults). None is `NOT ASSESSED` (all parsed cleanly, 0 read errors). The
uniform blocker is **pre-curation stage**, not insufficient data volume.

## Strongest available candidate

**None qualifies.** The closest-to-curation observations are CAND-01 (a few
authored Space-type documents) and CAND-05 (human-`reviewed` states + a `context`
document), but **both still declare 0 dependency edges**, so neither can exercise
the PR #90 core scenarios (multi-hop `path`, reverse `affected`, hub suppression,
digest exclusion). No winner is manufactured.

## Missing authorization and operator-question evidence

- **Authorization:** no signed retention/use/cross-engagement authorization was
  found for any candidate. Filename scans surfaced content named `nda`/`approval`/
  `retention`/`sign-off`, but — consistent with the verified Stanza precedent
  (such matches were `type: entity`/evidence *content*) and the no-body-read
  discovery rule — these are client content, not validation authorizations.
- **Operator questions:** no attributable, recurring operator-question records
  were found. Filename matches for `question`/`faq`/`operator` are, by the same
  precedent, client content, not tool-usage question logs.
- **Baseline friction:** no attributable friction/workflow-timing evidence was
  found. This gap would remain even for a graph-rich corpus.

## Exact next step

Because **no qualified candidate exists**, the recommended next step is to
**pause graph-traversal demand validation** and open a **separate discovery
track** on *whether and how Folio operators create curated Space relations*
(`depends_on`/`draws_from`) in real engagements — i.e., whether the curation
stage that would populate the dependency graph is ever run, and if not, why.

Explicitly **not** recommended: creating artificial relations to make the graph
testable; writing a graph specification; implementing any runtime. In parallel, a
qualified future run would still require (1) authorization review, (2) collection
of 10–15 attributable recurring operator questions, and (3) a later real-demand
validation run against an authorized, genuinely curated corpus.

## No specification or implementation authorized

This discovery run authorizes nothing beyond further discovery. No projection,
resolver, CLI command, schema, cache, or graph specification is authorized. The
demand verdict remains **`NOT EVALUATED`**.
