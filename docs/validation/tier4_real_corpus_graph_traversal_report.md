---
id: tier4_real_corpus_graph_traversal_report
title: "Tier 4 Graph-Traversal Demand Validation — Real Corpus Run"
type: validation_report
status: complete
created: 2026-07-17
review_status: clean
depends_on:
  - tier4_graph_traversal_demand_report
  - graphify_lessons_for_folio
---

# Tier 4 Graph-Traversal Demand Validation — Real-Corpus Run

## Executive decision

**Demand-gate verdict: `NOT EVALUATED`.**
**Corpus qualification result: `UNSUITABLE as the representative curated corpus for PR #90 demand validation`.**

This is a statement about *this corpus's fitness as demand-validation evidence*,
not a judgment about the graph-traversal proposal's merit. Three distinct
questions must not be conflated:

1. **Corpus suitability** — can this corpus serve as the representative curated
   vault the demand gate needs? **No** (see profile below).
2. **Real-demand evidence** — do real, attributable, recurring operator questions
   show materially-awkward workflows that justify P0? **Not evaluated** (the
   evidence is absent, not disproven).
3. **Future implementation thresholds** (scope/identity 100%, traversal ≥90%,
   explanation 100%) — **Not evaluated** (no implementation exists to score).

The absence of curated relations in *this* corpus does **not** demonstrate that
graph traversal lacks value; it reflects the corpus's pre-curation pipeline
stage. The verdict is therefore `NOT EVALUATED`, **not** `NO-GO`.

A real, locally-available Folio corpus was inspected read-only. It is a genuine
multi-client Folio *library*, but it is a **Tier-1/2 capture + Tier-3 entity /
diagram-extraction vault** — **not** a curated Tier-4 Space-document graph. The
canonical directed dependency relations that the proposed graph-traversal
operations (`explain`, directed `path`, relation-aware `affected`) are built on
are **absent**: `depends_on = 0`, `draws_from = 0`, `relates_to = 0`,
`instantiates = 0`. The only populated relations are `impacts` (10 edges,
Time→Space bridge — not in the `path`/`affected` dependency set) and a single
`supersedes` edge. There are **no digest documents** and **no `supersedes`
cycles**. In addition, **no signed retention/use authorization** and **no real,
attributable recurring operator questions** were found.

Three independent, individually-sufficient reasons force `NOT EVALUATED`:

1. **Authorization gap** (checklist #1, #7): the vault is real but not sanitized,
   and no signed retention/publication/cross-engagement authorization exists.
   The controlling prompt explicitly states it "is not a signed retention/
   publication record."
2. **No real recurring-question evidence** (checklist #2): zero attributable
   operator-question records exist in the corpus or in `folio.love`; only
   *inferred* candidates (which cannot satisfy the gate) are available.
3. **Corpus is not representative / dependency coverage absent** (checklist #3):
   with 0 dependency edges, 0 digests, and ≤1 version edge, the corpus cannot
   exercise or produce gold sets for the proposal's core operations.

This is **not** a `NO-GO`: no evidence affirmatively shows current workflows are
adequate, that a *representative curated* vault's relation coverage is
insufficient, or that questions do not recur. The empty relation graph reflects
that this vault sits at a pre-curation pipeline stage, not that curated
consulting work lacks dependencies. It is **not** a `GO`: real demand was not
demonstrated.

The three PR #89 implementation thresholds (scope/identity 100%, traversal
correctness ≥90%, explanation completeness 100%) remain **`NOT EVALUATED`** — no
product traversal implementation exists, and no real topology exists to exercise.

## Corpus and confidentiality boundary

- **Authorization exercised:** local, read-only inspection; local computation of
  sanitized aggregate statistics; local preparation of validation artifacts.
- **Not authorized / not done:** no corpus modification; no committing of corpus
  files, excerpts, titles, identifiers, names, or mappings; no upload of corpus
  content to any external service, model, subagent, or tool; no branch push / PR
  / issue. The controlling prompt is **not** a signed retention/publication
  authorization, and is recorded as such.
- **Privacy method:** every document, engagement, and client is referenced only
  by a stable local alias (`D####`, `E##`, `C##`). No real ids, titles, relation
  targets, client names, or PII appear in any artifact. The real→alias mapping
  was held only in a temporary local file outside git and deleted at completion
  (see session log). The literal corpus path is redacted to `$CORPUS_ROOT`.
- **No subagents/models saw corpus content.** All corpus handling was inline in
  the primary agent using read-only standard-library tooling.

## Sanitized aggregate profile

Read-only inventory of the corpus `library/` tree (stdlib-only parse of
frontmatter + `registry.json`).

| Metric | Value |
|---|---|
| Markdown files scanned (`library/` tree) | 578 |
| With parseable frontmatter | 576 (2 without frontmatter → excluded from type tally) |
| Unique canonical nodes | 575 |
| Documents missing `id` (diagram sub-docs; path-id synthesized) | 212 |

**Count reconciliation (576 vs 575).** The file-level type distribution below sums
to **576**, which equals *documents-with-frontmatter*, not the node count. The
two figures differ by exactly **1**, caused by a **single duplicate canonical
`id`**: two `interaction` files declare the same `id` and collapse to one node
→ **575 unique canonical nodes**. The 2 files without frontmatter carry no `type`
and are excluded from the type tally. No malformed/unreadable files were found
(0 read errors). So: **578 markdown files → 576 with frontmatter → 575 unique
canonical nodes** (−2 no-frontmatter, −1 duplicate id). (A separate top-level
`README.md` outside `library/` also has no frontmatter and is not a document.)

**Document types (file-level; sums to 576 = docs-with-frontmatter):** `entity`
219 · `diagram` 212 · `interaction` 126 · `evidence` 16 · `correspondence` 3.
**Interaction subtypes:** internal_sync 86 · client_meeting 20 · research 16 ·
expert_interview 11 · workshop 5 · partner_check_in 4 · email_thread 3.
**Authority / curation:** `captured` 145, `L0` 145 (rest blank). **No L1–L3
curated documents.**
**Status:** unconfirmed 212 · complete 126 · active 19 · confirmed 7 · blank 212.

**Trust state (real) — with denominators.** Trust fields are *class-specific* auto
fields, so their counts are correctly less than the 576-document total:

- `review_status`: **eligible = 145 documents carry it** (the captured-source
  classes: interaction 126 + evidence 16 + correspondence 3 = 145). Distribution:
  **flagged 117 · clean 28** (file-level; 116 flagged at node-level after the one
  duplicate-id interaction is collapsed); **0 missing / other among the eligible
  145**. The remaining **431 documents (entity 219 + diagram 212) do not carry
  `review_status`** — they are not captured-source documents. So 145 ≠ 575.
- `extraction_confidence`: **numeric on 352 documents**, **absent on 224** (of the
  576 with frontmatter). Populated where an LLM analysis produced a confidence
  (interactions + diagrams + some evidence); largely absent on `entity` records.
  Value buckets over the 352: `<0.6`: 201 · `0.6–0.8`: 27 · `0.8–1.0`: 99 ·
  `==1.0`: 25. So 352 ≠ 575.

Neither denominator equals the corpus size because `review_status` and
`extraction_confidence` are populated only on the document classes that pass
through the relevant pipeline stage.

**Engagements / clients:** canonical `engagement` field resolves to **2**
distinct engagements (aliased E01=137 docs, E02=4 docs); `client` field resolves
to **5** distinct clients (C01–C05). (The `library/` directory layout shows
additional date-prefixed *source* groupings, but canonical engagement metadata
resolves to two.)

**Relation edges (the demand-critical evidence):**

| Relation | Docs declaring | Populated targets | In default `path`/`affected`? |
|---|---|---|---|
| `depends_on` | 0 | **0** | yes |
| `draws_from` | 0 | **0** | yes |
| `relates_to` | 0 | **0** | no (cross-ref) |
| `instantiates` | 0 | **0** | no (v1-deferred) |
| `impacts` | 127 (mostly `[]`) | **10** (8 source docs) | no (Time→Space bridge) |
| `supersedes` | 1 | **1** | no (version lineage) |

**Total populated relation edges in the entire corpus: 11.** Dependency edges
(`depends_on` + `draws_from`): **0**.

**Derived topology facts:** digest documents **0**; `supersedes` cycles **0**;
max dependency in/out-degree **0**; max `impacts` in-degree **2** → **no
high-fan-out hub nodes** (0 nodes ≥ any reasonable hub threshold). Duplicate
titles: 7 groups / 14 docs (6 groups after canonical-id de-duplication) → natural
ambiguity present. Unresolved relation targets: 1 (an `impacts` target).

**Writer provenance available:** `source_deck` 212 · `source_page` 212 ·
`human_overrides` 212 · `source_transcript` 126 · `source` 19 · `message_ids` 3 ·
`reviewed_artifacts` 2. This distinguishes **LLM-extraction** (diagrams) and
**capture** (interactions/correspondence) provenance, but **cannot** distinguish
**digest-aggregation** (0 digests) or **proposal-flow promotion** (no proposals /
canonical Space writes) writer classes.

## Evidence checklist (PR #90, seven requirements)

| # | Requirement | Status | Basis |
|---|---|---|---|
| 1 | Approved sanitized or explicitly retained real vault | **NOT AVAILABLE** | Real vault present locally but not sanitized; no signed retention/publication authorization; corpus `README` describes a private-archive *storage* posture, not a use authorization; controlling prompt disclaims being one. |
| 2 | 10–15 real recurring operator questions (attributable + recurrence) | **NOT AVAILABLE** | Zero attributable operator-question records found in corpus or `folio.love`. Only *inferred* candidates exist (prior PR #90 package), which by rule cannot satisfy the gate. Questions must not be invented from document contents. |
| 3 | Real directed-relation coverage / topology | **FAIL (insufficient)** | `depends_on`/`draws_from`/`relates_to`/`instantiates` = 0; `impacts` = 10 (not a dependency relation); `supersedes` = 1. No dependency topology for gold paths/affected sets. |
| 4 | Real trust-state + digest distributions | **PARTIAL** | Trust distribution real and rich (116–117 flagged / 28 clean; extraction_confidence n=352). **Digest distribution not available** (0 digest documents). |
| 5 | Natural ambiguity + versioning | **PARTIAL** | Ambiguity real (6–7 duplicate-title groups). **Versioning effectively absent** (1 `supersedes` edge, 0 chains, 0 cycles). |
| 6 | Baseline friction measurements | **NOT AVAILABLE** | No real questions to measure; `path`/`affected` have no real topology; corpus is not an Obsidian/Dataview vault; `folio graph` not run against the corpus (cache-write risk + empty graph). |
| 7 | Authorization record (use / retention / cross-engagement) | **NOT AVAILABLE** | No signed authorization found in corpus or `folio.love`. |

Summary: **0 pass · 2 partial (#4, #5) · 1 fail (#3) · 4 unavailable (#1, #2, #6,
#7)**. (#3 is a `FAIL` — dependency coverage was measured and is insufficient; the
other four are `UNAVAILABLE` — the evidence could not be gathered at all.) The two
load-bearing gates (authorization #1/#7 and real recurring questions #2) are
unavailable, and dependency coverage #3 fails because the proposal's substrate is
absent.

## Real-question evidence versus inferred candidates

- **Real, attributable operator questions found: 0.** No session logs, task
  records, validation transcripts, or retained workflow notes containing
  attributable, recurring operator questions were located in the corpus or in
  `folio.love`.
- **Inferred candidate questions:** the prior PR #90 package lists inferred
  candidate questions for a *curated* vault. These are explicitly **not** real
  demand evidence and are **not** relied upon here. They are also moot for this
  corpus, which lacks the dependency graph such questions would target.

## Scenario coverage and sanitized oracles

The PR #90 package specifies **14 scenarios** (4 `explain` / 3 directed `path` /
4 `affected` / 3 cross-cutting, incl. ≥2 weakeners). Against this real corpus:

- **Constructible from real topology (9 scenarios), all in the
  scope/identity/refusal/empty/weakener family:** exact resolution + flagged
  trust surfacing; ambiguous-title refusal; single `supersedes` backlink
  (weakener); in-scope directed-path *disconnection*; cross-engagement endpoint
  *refusal* + negative control; out-of-engagement `affected` seed refusal;
  in-scope `affected` empty result with exclusion disclosure; active-engagement
  resolver refusal; relation-awareness (`impacts` disclosed by `explain` but
  excluded from dependency traversal).
- **NOT constructible (the demand-justifying core):** multi-hop directed `path`
  provenance chains; blast-radius `affected`; **hub suppression** (no hubs);
  **digest exclusion** (no digests); cross-client `relates_to` (none); version
  lineage chains and **`supersedes` cycle safety** (≤1 edge). These have **zero
  real topology** and were **not padded** with fabricated data.

**Shortfall: 9 of 14, and none of the value-demonstrating scenarios.** Per the
task rule, the package was not padded; the shortfall is reported and drives the
verdict.

**Method + code correctness proven independently.** The deterministic,
standard-library-only validator
[`tests/validation/tier4_real_corpus_graph_traversal_oracles.py`](../../tests/validation/tier4_real_corpus_graph_traversal_oracles.py)
computes gold outputs over the committed aliased fixture and **self-checks 22
invariants, exiting non-zero on any violation** (the upgrade over PR #90's
print-only oracle). One invariant reconciles the fixture's full-corpus
`aggregate` scope against its resolved `nodes`/`edges` subset
(`len(edges) == corpus_edges − unresolved_targets`), so the corpus-scope counts
cannot silently diverge from the edges actually exercised. Because the real corpus has 0 dependency edges, the
traversal / hub-suppression / digest+flag-exclusion *code* is proven on a small,
clearly-labelled **synthetic control graph** (not counted as real evidence), and
a **negative control** proves the cross-engagement refusal comes from the scope
gate, not edge-absence. Determinism and the non-zero-exit self-check were both
verified (twice-run diff identical; a tampered fixture trips 4 invariants and
exits 1). The sanitized oracle receipt is preserved in the session log.

## Baseline-friction findings

Not measurable on this corpus. There are no real attributable operator questions
to time; the `path`/`affected` workflows have no real dependency topology to
exercise; the corpus is not an Obsidian vault (`.obsidian` absent) and has no
Dataview configuration; and `folio graph` was deliberately **not** run against
the corpus to avoid any cache mutation (and would report an empty relation
graph). No historical error rates are claimed; none exist.

## Limitations and missing evidence

- **Environmental:** corpus access is gated by macOS Full Disk Access; inspection
  proceeded only after the grant.
- **Parser:** frontmatter was parsed with a conservative stdlib parser (YAML
  subset). Relation-field extraction was cross-checked with an independent scan
  (block-sequence at column 0) and with raw token grep; dependency-edge counts of
  0 are corroborated by all three methods.
- **Missing to re-run the gate:** (a) a signed retention/use/cross-engagement
  authorization; (b) a **representative curated vault** with real
  `depends_on`/`draws_from` topology, real digests, and real `supersedes`
  lineage; (c) real, attributable, recurring operator questions with recurrence
  signal; (d) baseline friction observations for those questions.

## Demand-gate verdict

### `NOT EVALUATED`

An approved, representative curated corpus and the required demand evidence
(authorization; real recurring decision-relevant questions; real dependency
topology) were unavailable. This is not a `NO-GO` (no affirmative adequacy /
representative-insufficiency / non-recurrence finding) and not a `GO` (no real
demand demonstrated).

## Implementation thresholds — separately `NOT EVALUATED`

| PR #89 threshold | Status |
|---|---|
| Scope & identity invariants: 100% | **NOT EVALUATED** (no implementation; no approved corpus) |
| Traversal correctness: ≥90% | **NOT EVALUATED** (no implementation; no real topology) |
| Explanation completeness: 100% | **NOT EVALUATED** (no implementation) |

Method-readiness (deterministic self-checking validator, negative control,
determinism) is demonstrated, but that is **not** a threshold pass.

## Exact next authorization implied

Because the verdict is `NOT EVALUATED`, **no specification and no implementation
work is authorized.** The next authorized step is to obtain, together:

1. a **signed retention/use authorization** covering this corpus, its retention,
   and any cross-engagement scope; and
2. a **representative curated Folio vault** exhibiting real
   `depends_on`/`draws_from` topology, real digests, and real `supersedes`
   lineage; and
3. **real, attributable, recurring operator questions** with recurrence signal;

then re-run this package against that corpus. Only a subsequent `GO` would
authorize a future *specification* (active-engagement resolver, in-memory
document projection, `graph explain`, directed `graph path`, bounded
`graph affected`) — still not an implementation.

## No runtime implementation performed

No graph projection, runtime, CLI command, schema, cache, entity traversal,
proposal overlay, graph database, or MCP integration was built or modified. This
run is documentation + a standalone validation script only.

## Artifacts produced

- `docs/validation/tier4_real_corpus_graph_traversal_report.md` (this file)
- `docs/validation/tier4_real_corpus_graph_traversal_session_log.md`
- `docs/validation/tier4_real_corpus_graph_traversal_chat_log.md`
- `docs/validation/tier4_real_corpus_graph_traversal_prompt.md`
- `tests/validation/tier4_real_corpus_graph_traversal_oracles.py` (self-checking validator)
- `tests/validation/tier4_real_corpus_graph_traversal_fixture.json` (sanitized aliased fixture)
