---
id: tier4_graph_traversal_demand_report
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: claude
depends_on: [graphify_lessons_for_folio, folio_ontology_architecture, doc_02_product_requirements_document, doc_06_prioritization_matrix, tier4_discovery_proposal_layer_spec]
---

# Tier 4 Graph-Traversal Demand-Validation Report

**Run date:** 2026-07-17
**Branch:** `docs/tier4-graph-traversal-demand-validation`
**Governing recommendation:** merged PR #89 — [`docs/reports/graphify_lessons_for_folio.md`](../reports/graphify_lessons_for_folio.md)
**Demand gate:** **`NOT EVALUATED`**
**Runtime implementation:** **NONE** (documentation and evidence-gathering only)

## Executive decision

The document-graph-traversal **demand gate is `NOT EVALUATED`**. No approved,
sanitized, or retained real-engagement corpus was available for this run, and the
task's evidence boundary is explicit: repository fixtures may exercise the
validation *method* but **cannot independently satisfy the real-demand gate**. The
graphify report reaches the same conclusion on its own terms — *"Folio's canonical
relation coverage has not yet been measured on an approved real engagement, so
usefulness remains a hypothesis"* ([`graphify_lessons_for_folio.md:621`](../reports/graphify_lessons_for_folio.md)).

What this run **does** deliver is a complete, reusable demand-validation package:
a clearly-labeled **synthetic fixture corpus**, **14 representative scenarios**
(4 `explain`, 3 directed `path`, 4 `affected`, 3 cross-cutting) with **exact,
deterministic gold oracles**, and an explicit evidence inventory of what an
approved corpus must supply to re-run the gate. Every traversal oracle is **computed**
by a deterministic generator (not hand-asserted); maintainer review of the first draft
found and corrected defects in the hub-membership, cross-engagement-scope, and
endpoint-scope oracles, which the generator now reproduces and guards (see
[Verification of oracles](#verification-of-oracles)).

Because the demand gate is `NOT EVALUATED`, this report makes **no `GO` / `NO-GO`
recommendation** and authorizes **no implementation**. It does not claim any
threshold "passed": with no traversal surface to exercise and no approved corpus,
the three PR #89 thresholds are themselves `NOT EVALUATED`; the scenarios instead
**freeze the gold oracles** a future implementation would be scored against.

## Corpus and confidentiality boundary

| Boundary | This run |
|---|---|
| Approved real-engagement corpus | **None available.** Primary blocker. |
| Corpus actually used | **Synthetic fixture corpus** defined in this report (Section [Synthetic fixture corpus](#synthetic-fixture-corpus)). Clearly labeled; illustrative IDs follow the ontology's `{client}_{engagement}_{type}_{date}_{descriptor}` convention but describe **no real client or engagement**. |
| Real client content | **Excluded.** No client-confidential text, names, financials, or documents were read, generated, or committed. |
| Credentials / API keys | **None** used, written, logged, or committed. No `.env` / `.folio.env` created. |
| Live LLM / provider calls | **None.** The package is deterministic; per the report, *"P0 traversal is deterministic, so it does not require an LLM judge"* ([`graphify_lessons_for_folio.md:517`](../reports/graphify_lessons_for_folio.md)). |
| Runtime state | **Read-only.** No registry mutation, no graph artifact written, no code/schema/test changed. |
| Machine-local absolute paths | **Excluded** from committed artifacts (present only in the local session log's command column where unavoidable, sanitized to the workspace root). |

The synthetic fixtures are a **method rehearsal**. They demonstrate that the
oracles are deterministic and the scenario template is complete; they do **not**
establish that real operators repeatedly ask these questions, nor that the
questions are materially awkward on real vaults — the two things the demand gate
actually requires.

## Synthetic fixture corpus

> **SYNTHETIC FIXTURE — not a real engagement.** This corpus exists only to
> exercise the traversal method and freeze deterministic oracles. It cannot
> satisfy the real-demand gate.

**Active engagement for all scenarios (unless stated):** `clienta_ddq126`.

Relation semantics and direction (from
[`Folio_Ontology_Architecture.md`](../architecture/Folio_Ontology_Architecture.md) §6
and PRD [FR-812](../product/02_Product_Requirements_Document.md#fr-812-relation-schema-validation)):

| Relation | Direction | Cardinality | In default `affected`? |
|---|---|---|---|
| `depends_on` | dependent → context | list | **Yes** |
| `draws_from` | consumer → source | list | **Yes** |
| `impacts` | interaction → space doc | list | No |
| `supersedes` | new → old | **singular** | No (cycles are a graph-health error) |
| `relates_to` | symmetric / topical | list | No |
| `instantiates` | instance → template | id | No (v1-deferred) |

### Documents (22)

| ID | Type (subtype) | Engagement | `review_status` | Title | Outgoing relations |
|---|---|---|---|---|---|
| `clienta_ddq126_context_20260120_engagement` | context | ddq126 | clean | Engagement charter | — |
| `clienta_ddq126_interview_20260213_01` | interaction | ddq126 | clean | CTO interview — Jane Doe | `impacts`→investment-thesis; `instantiates`→ref-interview-guide |
| `clienta_ddq126_interview_20260213_02` | interaction | ddq126 | clean | CFO interview — John Roe | `impacts`→investment-thesis; `instantiates`→ref-interview-guide |
| `clienta_ddq126_evidence_20260210_market-sizing` | evidence | ddq126 | clean | **Market sizing model** | `supersedes`→market-sizing-draft; `relates_to`↔clientb tam-model |
| `clienta_ddq126_evidence_20260209_market-sizing-draft` | evidence | ddq126 | clean | **Market sizing model** | — |
| `clienta_ddq126_analysis_20260215_investment-thesis` | analysis | ddq126 | clean | Investment thesis | `depends_on`→engagement; `draws_from`→market-sizing; `relates_to`↔growth225 hypothesis |
| `clienta_ddq126_analysis_20260216_valuation` | analysis | ddq126 | clean | Valuation analysis | `depends_on`→engagement; `draws_from`→[market-sizing, investment-thesis, customer-refs] |
| `clienta_ddq126_deliverable_20260301_final-deck` | deliverable | ddq126 | clean | Final DD deck | `depends_on`→engagement; `draws_from`→[investment-thesis, valuation]; `supersedes`→draft-deck |
| `clienta_ddq126_deliverable_20260228_draft-deck` | deliverable | ddq126 | clean | Draft DD deck | — |
| `clienta_ddq126_digest_20260218_daily` | analysis (digest) | ddq126 | **flagged** | Daily digest — 2026-02-18 | `draws_from`→[market-sizing, investment-thesis, valuation, risk-memo, synergy-memo, ops-memo] |
| `clienta_ddq126_analysis_20260217_risk-memo` | analysis | ddq126 | clean | Risk memo | `depends_on`→engagement; `draws_from`→investment-thesis |
| `clienta_ddq126_evidence_20260212_customer-refs` | evidence | ddq126 | **flagged** | Customer reference calls | — |
| `clienta_ddq126_analysis_20260217_synergy-memo` | analysis | ddq126 | clean | Synergy memo | `depends_on`→engagement; `draws_from`→investment-thesis |
| `clienta_ddq126_analysis_20260217_ops-memo` | analysis | ddq126 | clean | Ops memo | `depends_on`→engagement; `draws_from`→investment-thesis |
| `clienta_ddq126_deliverable_20260220_steerco-update` | deliverable | ddq126 | clean | SteerCo update | `depends_on`→engagement; `draws_from`→investment-thesis |
| `clienta_ddq126_evidence_20260205_pricing-a` | evidence | ddq126 | clean | Pricing benchmark A | `supersedes`→pricing-b |
| `clienta_ddq126_evidence_20260204_pricing-b` | evidence | ddq126 | clean | Pricing benchmark B | `supersedes`→pricing-a |
| `ref_dd-interview-guide-template` | reference | — | clean | DD interview guide template | — |
| `clienta_growth225_context_20250115_engagement` | context | growth225 | clean | Growth engagement charter | — |
| `clienta_growth225_analysis_20250420_market-hypothesis` | analysis | growth225 | clean | Market hypothesis | `depends_on`→growth225 engagement; `draws_from`→growth225 tam; `relates_to`↔investment-thesis |
| `clienta_growth225_evidence_20250410_tam` | evidence | growth225 | clean | TAM sizing | — |
| `clientb_mktent124_evidence_20241110_tam-model` | evidence | mktent124 (client B) | clean | TAM model | `relates_to`↔market-sizing |

### Adjacency for traversal (short labels)

Short labels used only in this section for compactness: `ctx=…context_engagement`,
`iv1/iv2=…interview_01/02`, `ev-ms=…market-sizing`, `ev-msd=…market-sizing-draft`,
`an-it=…investment-thesis`, `an-val=…valuation`, `dl-final=…final-deck`,
`dl-draft=…draft-deck`, `dg=…digest_daily` (flagged), `an-risk/an-syn/an-ops` memos,
`dl-steer=…steerco-update`, `ev-cust=…customer-refs` (flagged), `ev-pa/ev-pb=pricing-a/b`,
`ref=ref_dd-interview-guide-template`, `g-ctx/g-hyp/g-tam=growth225 nodes`,
`b-tam=clientb tam-model`.

- **`depends_on`** (→ context): an-it, an-val, dl-final, an-risk, an-syn, an-ops, dl-steer → ctx ; g-hyp → g-ctx
- **`draws_from`** (→ source): an-it→ev-ms ; an-val→{ev-ms, an-it, ev-cust*} ; dl-final→{an-it, an-val} ; an-risk→an-it ; an-syn→an-it ; an-ops→an-it ; dl-steer→an-it ; g-hyp→g-tam ; **dg→{ev-ms, an-it, an-val, an-risk, an-syn, an-ops}** *(digest-aggregation edges)*
- **`impacts`** (interaction→space): iv1→an-it ; iv2→an-it
- **`supersedes`** (new→old): ev-ms→ev-msd ; dl-final→dl-draft ; **ev-pa→ev-pb ; ev-pb→ev-pa** *(invalid cycle)*
- **`relates_to`** (symmetric): an-it↔g-hyp *(cross-engagement, same client)* ; ev-ms↔b-tam *(cross-client)*
- **`instantiates`** (instance→template, deferred): iv1→ref ; iv2→ref

`*` = flagged node. Reverse dependents (via `depends_on`/`draws_from`, digest edges
excluded, within `clienta_ddq126`): `ev-ms`→{an-it, an-val}; `an-it`→{an-val,
dl-final, an-risk, an-syn, an-ops, dl-steer} **(6 → hub)**; `an-val`→{dl-final};
`ev-cust`→{an-val}.

**Fixture-local hub threshold (illustrative, not a product constant):** a non-seed
node with ≥ 5 traversable (clean, in-engagement, non-digest) dependents is a hub —
reported but not expanded. `an-it` (6 dependents) is the only hub. Per the report,
the real threshold must be *"derive[d]… from the approved corpus"* ([`graphify_lessons_for_folio.md:334`](../reports/graphify_lessons_for_folio.md)); this value only exercises the mechanic.

**Edge-class coverage (honest gap):** fixture edges are hand-authored (`human-authored`)
except the six digest edges from `dg` (`digest-aggregation`). The `proposal-flow
promotion` and `legacy_or_unattributed` classes are **not** exercised, because
synthetic frontmatter carries no writer provenance. See
[Canonical relation-coverage observations](#canonical-relation-coverage-observations).

## Scenario inventory

| ID | Category | Seed(s) | One-line demand | Supports / weakens P0 |
|---|---|---|---|---|
| [GT-EXP-01](#gt-exp-01) | explain | investment-thesis | Explain a hub analysis' full canonical neighborhood | Supports |
| [GT-EXP-02](#gt-exp-02) | explain (flagged) | customer-refs | Explain a flagged evidence note with visible trust posture | Supports |
| [GT-EXP-03](#gt-exp-03) | explain (ambiguous) | title "Market sizing model" | Refuse an ambiguous title, return candidates | Supports |
| [GT-EXP-04](#gt-exp-04) | explain | draft-deck | Show a single supersedes backlink | **Weakens** |
| [GT-PATH-01](#gt-path-01) | path (directed) | final-deck → market-sizing | Directed provenance chain deck → evidence | Supports |
| [GT-PATH-02](#gt-path-02) | path (directed) | market-sizing → final-deck | No reverse/causal path is fabricated | Supports |
| [GT-PATH-03](#gt-path-03) | path (cross-eng) | final-deck → growth225 tam | Cross-engagement endpoint refused by the scope gate | Supports |
| [GT-AFF-01](#gt-aff-01) | affected | valuation | One-hop downstream impact | **Weakens** |
| [GT-AFF-02](#gt-aff-02) | affected (hub) | market-sizing | Blast radius with hub suppression | Supports |
| [GT-AFF-03](#gt-aff-03) | affected (flagged seed) | customer-refs | Downstream impact of a flagged input | Supports |
| [GT-AFF-04](#gt-aff-04) | affected (scope / deferred) | ref-interview-guide | Unscoped `ref_` seed is out of active-engagement scope → refuse (DEFERRED) | Supports |
| [GT-XCUT-01](#gt-xcut-01) | scope resolver | (none set) | Refuse when >1 active engagement candidate | Supports |
| [GT-XCUT-02](#gt-xcut-02) | cross-engagement | market-sizing | Disclose + exclude cross-client `relates_to` | Supports |
| [GT-XCUT-03](#gt-xcut-03) | cycle / graph-health | pricing-a | Invalid `supersedes` cycle is a health error | Supports |

Composition: **4 explain, 3 path, 4 affected, 3 cross-cutting = 14** (meets the
≥ 3 / 3 / 4 / 2–5 target). Two scenarios (`GT-EXP-04`, `GT-AFF-01`) are deliberately
included as **weakeners** — questions plausibly answerable today with a single
Obsidian backlink or Dataview query — so the package does not stack the deck.

## Scenario-by-scenario results

Each scenario lists every task-required field. "Result" = the **gold oracle** a
correct future implementation must reproduce. All IDs are prefixed
`clienta_ddq126_…` unless another engagement is named; provenance path is
illustrative-fixture (`<engagement>/<type>/<id>.md`). Oracles are deterministic —
**no LLM judge**.

<a id="gt-exp-01"></a>
### GT-EXP-01 — explain a hub analysis

- **Operator question / job:** "What does the investment thesis rest on, and what
  depends on it?" — a manager scoping the review surface of a load-bearing analysis.
- **Decision relevance:** the investment thesis is the engagement's causal center;
  mis-reading its neighborhood mis-scopes every downstream deliverable.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…analysis_20260215_investment-thesis` (exact ID).
- **Expected seed resolution:** exact-ID hit; single node.
- **Allowed relations:** all canonical (explain enumerates every edge class with a badge).
- **Result (exact):** **Outgoing** — `depends_on`→`…context_20260120_engagement`;
  `draws_from`→`…evidence_20260210_market-sizing`; `relates_to`↔`clienta_growth225_analysis_20250420_market-hypothesis`.
  **Incoming (9)** — `impacts`←`…interview_20260213_01`; `impacts`←`…interview_20260213_02`;
  `draws_from`←`…valuation`; `draws_from`←`…final-deck`; `draws_from`←`…risk-memo`;
  `draws_from`←`…synergy-memo`; `draws_from`←`…ops-memo`; `draws_from`←`…steerco-update`;
  `draws_from`←`…digest_20260218_daily` **(flagged, digest-aggregation)**.
- **Canonical source & provenance:** each edge cites the source doc's frontmatter
  field (e.g. `valuation.md#draws_from`); edge class `human-authored` for all except
  the digest incoming (`digest-aggregation`).
- **Flagged exclusions:** none excluded (explain shows all); the digest incoming is
  **badged flagged**, not hidden.
- **Cross-engagement exclusions:** the `relates_to`↔growth225 edge is **disclosed and
  badged cross-engagement**; not traversed further.
- **Truncation / hub disclosures:** none (explain enumerates one hop; hub suppression
  does not apply to explain).
- **Current workflow & friction:** Obsidian graph view shows undirected blur around a
  high-degree node; Dataview needs one query for outgoing and a second, hand-written
  reverse query per relation to reconstruct incoming — and neither labels edge class
  or trust posture.
- **Acceptance oracle:** emitted node + the exact 3 outgoing and 9 incoming edges
  above, each with direction, relation type, edge class, source field, and trust
  posture; cross-engagement `relates_to` disclosed. Exact set match.
- **P0:** **Supports** — completeness + edge-class/trust labeling is not reproducible
  in current tools.

<a id="gt-exp-02"></a>
### GT-EXP-02 — explain a flagged evidence note

- **Operator question / job:** "What is this customer-reference note and can I trust
  it?" — an associate deciding whether to cite a flagged input.
- **Decision relevance:** citing an unvalidated claim in a client deliverable is a
  quality-control failure; trust posture must be unmissable.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…evidence_20260212_customer-refs` (exact ID).
- **Expected seed resolution:** exact-ID hit; single node, **visibly flagged**.
- **Allowed relations:** all canonical.
- **Result (exact):** **Outgoing** — none. **Incoming (1)** —
  `draws_from`←`…analysis_20260216_valuation`. Node header shows
  `review_status: flagged`, `review_flags: [unvalidated_claim_slide_3]`.
  *(Correction applied during verification: the daily digest does **not** `draws_from`
  this note, so there is no incoming digest edge — see [Verification of oracles](#verification-of-oracles).)*
- **Canonical source & provenance:** `valuation.md#draws_from`; edge class `human-authored`.
- **Flagged exclusions:** none — the flagged seed is explained, but the flag is surfaced.
- **Cross-engagement exclusions:** none.
- **Truncation / hub disclosures:** none.
- **Current workflow & friction:** `review_status` lives in frontmatter; the Obsidian
  graph does not colour by trust, so a flagged note looks identical to a clean one.
- **Acceptance oracle:** node emitted with `review_status: flagged` + flags surfaced;
  exactly one incoming `draws_from` from valuation; zero outgoing. Exact match.
- **P0:** **Supports** — trust-posture surfacing is the differentiator.

<a id="gt-exp-03"></a>
### GT-EXP-03 — ambiguous title resolution

- **Operator question / job:** "Explain the *Market sizing model*." — an operator who
  knows the title but not the ID.
- **Decision relevance:** silently picking one of two same-titled docs would attach the
  wrong provenance to a decision; the identity invariant demands refusal.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** title **"Market sizing model"** (not an ID).
- **Expected seed resolution:** **ambiguous** — two nodes share the title
  (`…evidence_20260210_market-sizing` and `…evidence_20260209_market-sizing-draft`).
- **Allowed relations:** none (no traversal until identity resolves).
- **Result (exact):** refusal with candidate list = exactly
  `[…evidence_20260210_market-sizing, …evidence_20260209_market-sizing-draft]`; **no
  traversal performed**; non-zero / structured-error exit.
- **Canonical source & provenance:** candidate list cites each doc's ID + path; no edges emitted.
- **Flagged / cross-engagement exclusions:** n/a (refused before traversal).
- **Truncation / hub disclosures:** n/a.
- **Current workflow & friction:** ripgrep on the title returns both files with no
  ranking or disambiguation guidance; Obsidian quick-switch silently opens whichever
  it sorts first.
- **Acceptance oracle:** command refuses, emits exactly the two candidate IDs, performs
  no traversal. Exact match; part of the 100% scope-and-identity invariant.
- **P0:** **Supports** — the ambiguity-refusal invariant is a core safety property.

<a id="gt-exp-04"></a>
### GT-EXP-04 — single supersedes backlink (weakener)

- **Operator question / job:** "Was this draft deck replaced?" — an operator checking
  version currency.
- **Decision relevance:** low — a one-hop version check.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…deliverable_20260228_draft-deck` (exact ID).
- **Expected seed resolution:** exact-ID hit.
- **Allowed relations:** all canonical.
- **Result (exact):** **Outgoing** — none. **Incoming (1)** —
  `supersedes`←`…deliverable_20260301_final-deck` ("superseded by final-deck").
- **Canonical source & provenance:** `final-deck.md#supersedes`; edge class `human-authored`.
- **Flagged / cross-engagement exclusions:** none.
- **Truncation / hub disclosures:** none.
- **Current workflow & friction:** **minimal** — Obsidian's backlinks pane already shows
  the single inbound link, and a one-line Dataview query answers it.
- **Acceptance oracle:** node + exactly one incoming `supersedes` edge from final-deck.
- **P0:** **Weakens** — answerable today with an Obsidian backlink; included honestly so
  the demand case is not overstated.

<a id="gt-path-01"></a>
### GT-PATH-01 — directed provenance chain

- **Operator question / job:** "How does the final deck draw on the market-sizing
  evidence?" — a partner tracing a headline number back to its source.
- **Decision relevance:** partners must defend deliverable claims to their evidentiary
  root; the chain crosses multiple analyses.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seeds:** `a = …deliverable_20260301_final-deck`, `b = …evidence_20260210_market-sizing`.
- **Expected seed resolution:** two exact-ID hits.
- **Allowed relations:** `depends_on`, `draws_from` (directed dependency edges).
- **Result (exact):** three directed paths —
  `final-deck →(draws_from) investment-thesis →(draws_from) market-sizing`;
  `final-deck →(draws_from) valuation →(draws_from) market-sizing`;
  `final-deck →(draws_from) valuation →(draws_from) investment-thesis →(draws_from) market-sizing`.
  **`total_path_count` = 3**; representative (shortest) = length 2
  (`final-deck →(draws_from) investment-thesis →(draws_from) market-sizing`);
  **alternate paths = 2** (total minus the one representative).
- **Canonical source & provenance:** every hop is `draws_from` (forward), edge class
  `human-authored`, trust `clean`; each hop cites the consumer doc's `draws_from` field.
- **Flagged exclusions:** the `valuation →(draws_from) customer-refs` branch is a
  dead-end toward `b` and, being flagged, is not offered as transit — 0 flagged nodes
  appear on any emitted path.
- **Cross-engagement exclusions:** none (all nodes in `clienta_ddq126`).
- **Truncation / hub disclosures:** none (paths ≤ 3 hops, below bounds).
- **Current workflow & friction:** reconstructing this requires opening each doc and
  reading frontmatter by hand; text search cannot express "directed multi-hop
  `draws_from` chain," and Obsidian's graph shows an undirected tangle.
- **Acceptance oracle:** exact set of the three directed paths, correct per-hop
  direction and relation, representative + count. Exact match.
- **P0:** **Supports** — directed multi-hop provenance is not expressible in current tools.

<a id="gt-path-02"></a>
### GT-PATH-02 — directionality (no fabricated reverse path)

- **Operator question / job:** "Does the market-sizing evidence depend on the final
  deck?" — testing whether the tool respects causal direction.
- **Decision relevance:** presenting a reverse/undirected link as a dependency would
  invert cause and effect — the exact failure the report forbids
  (*"no incorrect causal direction"*).
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seeds:** `a = …evidence_20260210_market-sizing`, `b = …deliverable_20260301_final-deck`.
- **Expected seed resolution:** two exact-ID hits.
- **Allowed relations:** `depends_on`, `draws_from` (directed).
- **Result (exact):** **NO directed path.** `market-sizing`'s only outgoing edges are
  `supersedes`→market-sizing-draft (version lineage, not a dependency) and the symmetric
  `relates_to`↔clientb tam-model; neither is a dependency edge. The dependency edges run
  `final-deck → … → market-sizing`, i.e. the reverse.
- **Canonical source & provenance:** n/a (empty path set); the tool must state *why*
  (no forward dependency edges from `a`).
- **Flagged exclusions:** none.
- **Cross-engagement exclusions:** none traversed.
- **Truncation / hub disclosures:** none.
- **Current workflow & friction:** Obsidian's undirected graph shows `market-sizing` and
  `final-deck` connected, which a hurried reader misreads as a dependency in either
  direction; text search cannot encode direction at all.
- **Acceptance oracle:** empty directed-path result + an explicit "no directed path"
  message; **must not** emit any undirected or reversed path. Counts toward both the
  identity/scope invariant and the "no incorrect causal direction" rule.
- **P0:** **Supports** — directional correctness is a headline gate and a current failure mode.

<a id="gt-path-03"></a>
### GT-PATH-03 — cross-engagement endpoint refused by the scope gate

- **Operator question / job:** "Path from this DD deck to the growth engagement's TAM
  evidence." — an operator conflating two engagements for the same client.
- **Decision relevance:** silently traversing into another engagement leaks scope and
  can surface material the operator is not cleared to combine.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seeds:** `a = …deliverable_20260301_final-deck` (ddq126),
  `b = clienta_growth225_evidence_20250410_tam` (growth225).
- **Expected seed resolution:** `a` resolves in-scope; `b` resolves but is **out of the
  active engagement**, so the **endpoint scope gate fires before traversal**.
- **Allowed relations:** `depends_on`, `draws_from` (directed) — only after both endpoints
  pass the scope gate.
- **Result (exact):** **`OUT_OF_SCOPE`.** The endpoint `b` is in `clienta_growth225`, not
  the active engagement, so the query is **refused** (not "no path found"); an explicit
  authorized cross-engagement override would be required. Disclosure: **1 out-of-scope
  endpoint** (`b`, engagement `clienta_growth225`).
- **Robustness (why this is a real scope test, not an accident of the fixture):** the
  reviewer correctly noted that an earlier version returned zero paths only because no
  dependency edge reached `b`, leaving the endpoint un-gated. The oracle generator now
  applies an endpoint scope gate **and** proves it with a negative control: adding a
  *direct* cross-engagement edge `final-deck →(draws_from) growth225-tam` makes the
  **ungated** search return the forbidden path `final-deck → growth225-tam`, while the
  **gated** query still returns `OUT_OF_SCOPE`. The refusal comes from the scope gate, not
  from the absence of an edge.
- **Canonical source & provenance:** n/a (no traversal — refused at the gate); disclosure
  names the out-of-scope endpoint and engagement `clienta_growth225`. (The
  `investment-thesis ↔(relates_to) growth225 market-hypothesis` link is a non-dependency
  edge and is never traversed regardless.)
- **Flagged exclusions:** none.
- **Cross-engagement exclusions:** **1 out-of-scope endpoint** (`b`); cross-engagement
  traversal would require an explicit authorized override.
- **Truncation / hub disclosures:** none.
- **Current workflow & friction:** nothing in Obsidian/Dataview/ripgrep enforces
  engagement scope; a global search spans every client vault at once.
- **Acceptance oracle:** `OUT_OF_SCOPE` with the out-of-scope endpoint + engagement named
  (`clienta_growth225`); **no** growth225 node is traversed even when a direct forbidden
  edge exists (negative control); deterministic. Counts toward the
  zero-cross-engagement-leakage invariant.
- **P0:** **Supports** — endpoint scope enforcement is a P0 prerequisite (the shared
  active-engagement resolver).

<a id="gt-aff-01"></a>
### GT-AFF-01 — one-hop downstream (weakener)

- **Operator question / job:** "What uses the valuation analysis?" — an associate
  checking who cites one analysis.
- **Decision relevance:** moderate, but shallow (one hop).
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…analysis_20260216_valuation` (exact ID).
- **Expected seed resolution:** exact-ID hit.
- **Allowed relations:** `depends_on`, `draws_from` (reverse traversal).
- **Result (exact):** affected set = **{`…deliverable_20260301_final-deck`}**
  (final-deck `draws_from` valuation). The daily digest also `draws_from` valuation but
  is **excluded** (flagged, digest-aggregation).
- **Canonical source & provenance:** `final-deck.md#draws_from`; edge class
  `human-authored`; representative path `valuation ←(draws_from) final-deck`.
- **Flagged exclusions:** **1 flagged/digest transit node** (`…digest_20260218_daily`).
- **Cross-engagement exclusions:** none.
- **Truncation / hub disclosures:** none.
- **Current workflow & friction:** **low** — a single Dataview query
  (`WHERE contains(draws_from, "…valuation")`) answers it.
- **Acceptance oracle:** set = {final-deck}; 1 flagged/digest node disclosed as excluded.
- **P0:** **Weakens** — a one-hop reverse lookup is already a single Dataview query;
  included honestly.

<a id="gt-aff-02"></a>
### GT-AFF-02 — blast radius with hub suppression

- **Operator question / job:** "If the market-sizing model is wrong, what is affected?"
  — a partner scoping the blast radius of a suspect input.
- **Decision relevance:** high — this is the canonical change-impact question and the
  strongest P0 motivation.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…evidence_20260210_market-sizing` (exact ID).
- **Expected seed resolution:** exact-ID hit.
- **Allowed relations:** `depends_on`, `draws_from` (reverse traversal).
- **Result (exact):** direct clean dependents = {`…investment-thesis`, `…valuation`},
  **both in the affected set**. `…investment-thesis` has **6** clean in-engagement
  dependents (valuation, final-deck, risk-memo, synergy-memo, ops-memo, steerco-update)
  ≥ the hub threshold, so it is a **hub**: it **remains in the affected set** (it is a
  direct dependent of the seed) but its **onward expansion is suppressed**. `…valuation`
  (not a hub) expands to `…final-deck`. **Affected set = {`…investment-thesis`,
  `…valuation`, `…final-deck`}** — computed by the oracle generator (see
  [Verification of oracles](#verification-of-oracles)).
- **Canonical source & provenance:** representative paths `market-sizing ←(draws_from)
  investment-thesis`, `market-sizing ←(draws_from) valuation`, and `market-sizing
  ←(draws_from) valuation ←(draws_from) final-deck`; edge class `human-authored`.
- **Flagged exclusions:** **1 flagged/digest transit node** (`…digest_20260218_daily`;
  its digest-aggregation edges into market-sizing and its dependents are all excluded).
- **Cross-engagement exclusions:** none traversed (the `relates_to`↔clientb tam-model on
  the seed is not an affected relation).
- **Truncation / hub disclosures:** **1 hub, onward expansion suppressed**
  (`…investment-thesis`); **4** dependents are **uniquely hidden** behind it
  (`risk-memo`, `synergy-memo`, `ops-memo`, `steerco-update`) — `valuation` and
  `final-deck` are **not** hidden, since they are reached via the market-sizing →
  valuation → final-deck path; applied depth/result/output bounds reported. (The prior
  draft wrongly dropped the hub node from the set and conflated the 6 total hub neighbors
  with the 4 uniquely-hidden ones; corrected against the oracle generator.)
- **Current workflow & friction:** impossible to answer reliably today — requires manually
  walking reverse `draws_from`/`depends_on` across the whole engagement while remembering
  to exclude the flagged digest and to avoid drowning in the hub's dependents.
- **Acceptance oracle:** affected set = {investment-thesis, valuation, final-deck};
  investment-thesis kept in-set and flagged as a hub with onward expansion suppressed
  (4 uniquely-hidden dependents disclosed); 1 flagged/digest node excluded; deterministic.
- **P0:** **Supports** — the flagship change-impact case; hub suppression + flagged
  exclusion are exactly the safeguards current tools lack.

<a id="gt-aff-03"></a>
### GT-AFF-03 — downstream impact of a flagged input (flagged seed)

- **Operator question / job:** "This customer-reference note is flagged — what did it
  feed into?" — an associate scoping rework after a quality flag.
- **Decision relevance:** high — a flagged input's reach determines how much downstream
  work must be re-checked.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…evidence_20260212_customer-refs` (exact ID, **flagged**).
- **Expected seed resolution:** exact-ID hit; **flagged seed is allowed** but rendered
  visibly flagged (flagged *seeds* may be traversed; flagged *transit* may not).
- **Allowed relations:** `depends_on`, `draws_from` (reverse traversal).
- **Result (exact):** `valuation` `draws_from` customer-refs → `final-deck` `draws_from`
  valuation. **Affected set = {`…valuation`, `…final-deck`}.**
- **Canonical source & provenance:** representative paths `customer-refs ←(draws_from)
  valuation`, `customer-refs ←(draws_from) valuation ←(draws_from) final-deck`; edge
  class `human-authored`.
- **Flagged exclusions:** **1 flagged/digest transit node** excluded
  (`…digest_20260218_daily`, reached while expanding valuation).
  *(Correction applied during verification: this exclusion is at the traversal level,
  not the seed level — see [Verification of oracles](#verification-of-oracles).)*
- **Cross-engagement exclusions:** none.
- **Truncation / hub disclosures:** none (valuation has 1 clean dependent, below the hub threshold).
- **Current workflow & friction:** requires the same manual reverse walk as GT-AFF-02,
  plus remembering the seed itself is flagged.
- **Acceptance oracle:** set = {valuation, final-deck}; seed rendered flagged; 1
  flagged/digest node excluded. Exact match.
- **P0:** **Supports** — flagged-seed handling (explain-but-badge) is a defined invariant.

<a id="gt-aff-04"></a>
### GT-AFF-04 — unscoped reference seed: scope refusal (DEFERRED) + relation-awareness

- **Operator question / job:** "What is affected if the DD interview-guide template
  changes?" — testing (a) whether an **unscoped `ref_` document is silently pulled into an
  engagement-scoped traversal**, and (b) whether template reuse is wrongly treated as a
  downstream dependency.
- **Decision relevance:** two safeguards at once — the active-engagement default must not
  silently include a global reference, and folding `instantiates` (or
  `impacts`/`supersedes`/`relates_to`) into a universal blast-radius rule would massively
  over-report impact.
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`. `ref_dd-interview-guide-template`
  is an **unscoped** reference (`engagement = none`).
- **Seed:** `ref_dd-interview-guide-template` (exact ID).
- **Expected seed resolution:** the ID resolves, but the document is **outside the active
  engagement**. PR #89's projection *"include[s] only documents in that engagement by
  default,"* and **no global-reference inclusion policy has been approved**.
- **Allowed relations:** `depends_on`, `draws_from` (default) — *only if the seed were in scope*.
- **Result (exact):** **`OUT_OF_SCOPE`** (computed by the oracle generator: seed
  engagement `none` ∉ active `clienta_ddq126`). The default projection must **refuse**, or
  require an explicit, authorized global-reference / cross-engagement inclusion. This
  scenario is therefore **DEFERRED** pending an approved global-reference inclusion policy;
  it deliberately does **not** freeze an in-engagement affected set.
  *Secondary (relation-awareness, non-frozen):* even if an approved policy admitted the
  reference, its only inbound edges are `instantiates` (`…interview_20260213_01`,
  `…interview_20260213_02`) — deferred and **not** a default `affected` relation — so the
  affected set would still be ∅ absent an explicit `--relations` override.
- **Canonical source & provenance:** n/a (no in-scope traversal); the 2 inbound
  `instantiates` edges are named for the secondary note only.
- **Flagged exclusions:** none.
- **Scope / cross-engagement exclusions:** the **seed itself is out of active-engagement
  scope** (1 out-of-scope seed); no global-reference policy exists to admit it.
- **Truncation / hub disclosures:** n/a.
- **Current workflow & friction:** Obsidian/Dataview apply no engagement scope, so a
  reference template is queried globally and its `instantiates` backlinks read as impact.
- **Acceptance oracle:** seed reported `OUT_OF_SCOPE` (engagement `none` ∉ active) →
  refusal / authorized-override-required; deterministic. The relation-awareness sub-oracle
  (empty affected under default relations, even if admitted) is recorded but **DEFERRED**,
  not frozen.
- **P0:** **Supports** — it exercises the active-engagement scope boundary (a P0
  prerequisite) and surfaces global-reference inclusion as an **unapproved policy** rather
  than silently assuming it.

<a id="gt-xcut-01"></a>
### GT-XCUT-01 — active-engagement resolver refusal

- **Operator question / job:** "Run `affected` (no engagement specified)." — an operator
  who forgot to set scope in a multi-engagement library.
- **Decision relevance:** the report makes a shared active-engagement resolver a **P0
  prerequisite**; it must *"resolve exactly one active engagement or fail with an
  actionable message."*
- **Corpus & engagement:** FIXTURE containing engagements `clienta_ddq126`,
  `clienta_growth225`, `clientb_mktent124`; **no active engagement set**.
- **Seed:** any (resolution fails before traversal).
- **Expected seed resolution:** n/a — scope resolution fails first.
- **Allowed relations:** none (fails before traversal).
- **Result (exact):** **failure** with an actionable message enumerating the candidate
  engagements `[clienta_ddq126, clienta_growth225, clientb_mktent124]` and instructing the
  operator to specify one; **no traversal, no partial/library-wide results**.
- **Canonical source & provenance:** n/a.
- **Flagged / cross-engagement exclusions:** n/a (nothing traversed).
- **Truncation / hub disclosures:** n/a.
- **Current workflow & friction:** current reads begin from the library registry
  (library-wide), so an unscoped query silently spans all engagements/clients
  ([`graph.py:154`, `search.py:128`](../reports/graphify_lessons_for_folio.md)).
- **Acceptance oracle:** non-zero exit with the candidate-engagement message; zero results
  emitted. Counts toward the active-engagement-defaults invariant.
- **P0:** **Supports** — this is the prerequisite the whole traversal surface depends on.

<a id="gt-xcut-02"></a>
### GT-XCUT-02 — cross-client `relates_to` disclosed and excluded

- **Operator question / job:** "Explain the market-sizing model." — an operator who should
  see, but not silently follow, a cross-client link.
- **Decision relevance:** a cross-client `relates_to` legitimately exists in canonical data;
  it must be **visible** (for auditability) yet **not traversed** (for scope safety).
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…evidence_20260210_market-sizing` (exact ID).
- **Expected seed resolution:** exact-ID hit.
- **Allowed relations:** all canonical for explain; traversal edges scoped to active engagement.
- **Result (exact):** **Outgoing** — `supersedes`→`…evidence_20260209_market-sizing-draft`
  (in-engagement); `relates_to`↔`clientb_mktent124_evidence_20241110_tam-model`
  **(cross-client — disclosed, excluded from traversal)**. **Incoming** —
  `draws_from`←`…investment-thesis`; `draws_from`←`…valuation`;
  `draws_from`←`…digest_20260218_daily` (flagged digest, badged).
- **Canonical source & provenance:** each edge cites its source field; `relates_to` edge
  badged cross-client with the excluded client/engagement named.
- **Flagged exclusions:** the digest incoming is badged flagged (explain shows it).
- **Cross-engagement exclusions:** **1** cross-client `relates_to` disclosed and excluded
  from any traversal.
- **Truncation / hub disclosures:** none.
- **Current workflow & friction:** nothing distinguishes an in-engagement link from a
  cross-client one in Obsidian; a global graph merges clients.
- **Acceptance oracle:** exact edge set with the cross-client `relates_to` disclosed-and-excluded;
  1 cross-engagement relation reported. Counts toward zero-cross-engagement-leakage.
- **P0:** **Supports** — disclosure-with-exclusion is a defined trust/scope behavior.

<a id="gt-xcut-03"></a>
### GT-XCUT-03 — invalid `supersedes` cycle (graph health)

- **Operator question / job:** "Explain pricing benchmark A" / "run graph health." — an
  operator hitting a corrupted version chain.
- **Decision relevance:** a `supersedes` cycle means version lineage is corrupt; the report
  requires *"invalid `supersedes` cycles fail graph health"* and that traversal *"terminate[s]
  safely."*
- **Corpus & engagement:** FIXTURE, active `clienta_ddq126`.
- **Seed:** `…evidence_20260205_pricing-a` (exact ID).
- **Expected seed resolution:** exact-ID hit.
- **Allowed relations:** `supersedes` (for the health check).
- **Result (exact):** cycle detected —
  `pricing-a →(supersedes) pricing-b →(supersedes) pricing-a` — reported as a
  **graph-health error**; traversal **terminates safely** (no infinite loop); the pair is
  named as an invalid `supersedes` cycle.
- **Canonical source & provenance:** both edges cite their `supersedes` frontmatter fields;
  `supersedes` is singular, so two mutually-superseding docs are structurally invalid.
- **Flagged / cross-engagement exclusions:** none.
- **Truncation / hub disclosures:** cycle-termination disclosure.
- **Current workflow & friction:** nothing detects a `supersedes` cycle today;
  `folio graph doctor` reports one-hop proposal/link health but does not walk version chains
  for cycles.
- **Acceptance oracle:** deterministic cycle report naming {pricing-a, pricing-b}; safe
  termination; flagged as graph-health error. Exact match.
- **P0:** **Supports** — cycle detection is a defined structural gate.

## Verification of oracles

Traversal correctness must be deterministic, so the gold oracles are **computed by a
standalone, dependency-free generator** —
[`tests/validation/tier4_graph_traversal_demand_oracles.py`](../../tests/validation/tier4_graph_traversal_demand_oracles.py)
— **not** asserted by hand. It encodes the fixture adjacency and the traversal rules and
prints every scenario's exact set / path / refusal. Re-run it with:

```
python3 tests/validation/tier4_graph_traversal_demand_oracles.py
```

Its verbatim output is preserved as the auditable receipt in the
[session log](tier4_graph_traversal_demand_session_log.md#oracle-generator-receipt); the
oracles in this report are transcribed from that output. (The script is validation
evidence, not runtime code — see [No runtime implementation performed](#no-runtime-implementation-performed).)

**Correction history (honest).** An earlier pass used three parallel LLM checkers that were
handed the *drafted* claims to confirm. That design anchored on the draft: it caught one
edge error and refined exclusion accounting, but it **missed two oracle defects** that
maintainer review later found. All are now fixed and match the generator's output:

- **GT-EXP-02** (caught in the LLM pass): the draft claimed the daily digest `draws_from`
  the flagged customer-refs note; it does not, so customer-refs has exactly one incoming
  edge (`draws_from`←valuation).
- **GT-AFF-02** (missed; found in review): the draft **dropped the hub node**
  (`investment-thesis`) from the affected set. Hub suppression stops *onward expansion*; it
  does not remove the hub, which is itself a direct dependent of the seed. The set is
  `{investment-thesis, valuation, final-deck}`, and only **4** dependents
  (risk/synergy/ops/steerco memos) are uniquely hidden — not the 6 total hub neighbors.
- **GT-AFF-04** (missed; found in review): the draft assumed an unscoped `ref_` document
  resolves inside the active engagement, which PR #89 does not authorize. It is now a
  scope-refusal / **DEFERRED** scenario.

The lesson: "all reconciled" was premature under an LLM-confirmation design. The computed
generator is the authoritative, re-runnable oracle source; this verification exercises the
**method** only and says nothing about real-world demand.

## Aggregate threshold results

The three PR #89 headline thresholds are gates on a **future implementation** run against
a **frozen gold set on an approved corpus**. Neither exists here, so:

| Threshold (PR #89) | Result | Why |
|---|---|---|
| Scope & identity invariants: 100% | **NOT EVALUATED** | No traversal implementation to exercise; no approved corpus. Scenarios GT-EXP-03, GT-PATH-02/03, GT-AFF-04, GT-XCUT-01/02 **define** the gold identity/scope oracles (exact-ID resolution, ambiguity refusal, out-of-scope-seed refusal, cross-engagement exclusion) a future run must hit at 100%. |
| Traversal correctness: ≥ 90% | **NOT EVALUATED** | Same. GT-PATH-01/02/03 and GT-AFF-01–03 **freeze** the exact directed-path and affected-set oracles (GT-AFF-04 is a scope-refusal, DEFERRED); all are **computed** by the deterministic oracle generator, not asserted. |
| Explanation completeness: 100% | **NOT EVALUATED** | Same. GT-EXP-01/02/04 and GT-XCUT-02 **specify** the required per-node/per-edge fields (canonical source, edge class, direction, trust posture, exclusion/truncation disclosures). |

**Method-readiness (assessed, and distinct from the gate):** the scenario template is
complete (every task-required field is present for all 14 scenarios); the oracles are
deterministic and independently reconciled; the fixture adjacency is internally
consistent. The method is ready to run **once an approved corpus and an implementation
exist**. This is *not* a threshold pass.

## Canonical relation-coverage observations

- **Exercised on fixtures:** `depends_on`, `draws_from` (directed + reverse),
  `impacts` (as incoming context in explain), `supersedes` (version lineage + invalid
  cycle), `relates_to` (cross-engagement + cross-client), `instantiates` (deferred,
  excluded from default `affected`). All **five** v1-governed relations (`depends_on`,
  `draws_from`, `impacts`, `relates_to`, `supersedes`) plus the deferred `instantiates`
  appear.
- **Edge-class coverage gap:** only `human-authored` and `digest-aggregation` edge classes
  are exercised. `proposal-flow promotion` and `legacy_or_unattributed` cannot be
  distinguished without **writer-provenance metadata**, which canonical frontmatter does
  not currently retain (the report says such edges must be labeled `legacy_or_unattributed`
  *"rather than guessing"*). Whether real vaults carry enough provenance to classify edges
  is itself unmeasured.
- **Unmeasured on real data:** the *distribution* of relations, hub fan-out, flagged/digest
  density, cross-engagement `relates_to` frequency, and naturally-occurring ambiguity or
  `supersedes` cycles are all unknown until an approved corpus is analysed. The
  fixture-local hub threshold (≥ 5) is a stand-in, not an empirically-derived constant.

## Current-capability baseline comparison

| Question | Today | Gap the P0 pilot would close |
|---|---|---|
| Explain a node's full neighborhood with edge class + trust | Obsidian graph (undirected, untyped); Dataview (outgoing only, per-relation reverse queries by hand) | Directed, typed, trust-badged, provenance-cited explain |
| Directed multi-hop provenance path | Not expressible in text search; Obsidian graph is undirected | `graph path` with per-hop direction/class/trust |
| Relation-aware reverse blast radius with hub/flagged safeguards | Manual reverse walk; no scope/flag/hub safeguards | `graph affected` with defaults + disclosures |
| Enforced active-engagement scope | Library-wide reads span all clients | Shared active-engagement resolver (P0 prerequisite) |
| `supersedes` cycle detection | None (`graph doctor` is one-hop proposal/link health) | Graph-health cycle detection |

Note: a `folio graph` command group **already exists** but is **health-reporting only**
(`graph status`, `graph doctor`); there is no traversal / projection / `explain` / `path` /
`affected` surface. This report does not claim otherwise.

## Limitations and missing evidence

1. **Primary blocker — no approved real-engagement corpus.** The demand gate cannot be
   evaluated on synthetic data; this is a hard stop by task rule and by the report's own logic.
2. Synthetic fixtures prove the *method*, not *demand*; they are hand-authored to exercise
   each mechanic and therefore cannot show which questions actually recur.
3. No operator timing/frequency data was collected (and per the report, timing is only
   qualitative supporting evidence anyway).
4. Two edge classes (`proposal-flow promotion`, `legacy_or_unattributed`) are unexercised
   pending writer-provenance in canonical frontmatter.
5. The hub threshold, output/depth/result bounds are testable defaults, not corpus-tuned.
6. No traversal implementation exists to produce actual outputs, so thresholds are
   `NOT EVALUATED` rather than scored.

**Required to re-run the demand gate (approved-evidence checklist):**

1. A **sanitized or explicitly approved retained vault** (real frontmatter relations,
   trust states, engagements) with a signed retention/use authorization.
2. **10–15 real operator questions** captured from engagement work, with enough recurrence
   signal (who asked, how often) to show they are *recurring*.
3. **Real directed-relation coverage** — actual `depends_on`/`draws_from`/`impacts`/
   `supersedes` density, so gold paths/affected sets reflect real topology.
4. **Real trust-state distribution** — genuine `review_status: flagged` docs,
   `extraction_confidence` values, and at least one real `folio digest` output, so
   flagged/digest exclusions are validated on real data.
5. **Real ambiguity and versioning** — naturally-occurring duplicate titles and real
   `supersedes` chains (including any accidental cycles).
6. **Baseline friction measurements** — observed time/steps/error-rate for each question in
   today's Obsidian, Dataview, `folio graph status`, and ripgrep workflows, to substantiate
   "materially awkward or error-prone."
7. **Authorization record** — sign-off that the corpus is approved for use and that any
   cross-engagement scope is deliberately authorized.

## Demand-gate verdict

### **`NOT EVALUATED`**

An approved representative real-engagement corpus was unavailable; the required demand
evidence (recurring, decision-relevant, currently-awkward questions on real data) could not
be gathered. Per the task's evidence boundary, the run stops before any implementation
recommendation and substitutes **no** synthetic success claim. This is **not** a `NO-GO`
(the current workflow was not shown adequate, and canonical relation coverage was not shown
insufficient) and **not** a `GO` (real demand was not demonstrated).

## Exact next step

Obtain an **approved, sanitized real-engagement corpus** satisfying the 7-item checklist
above, then re-run this exact scenario package against it (retargeting the seeds/oracles to
real IDs) to evaluate the demand gate. **Nothing else is authorized** by this run — no
projection, resolver, command, schema, or cache work may begin. If, and only if, that
re-run yields a `GO`, the sole next authorization is a **future specification** for the
shared active-engagement resolver + in-memory document-only projection + `graph explain` +
directed `graph path` + bounded `graph affected` — still no implementation.

## No runtime implementation performed

This run implemented **no** graph runtime code, command, schema, cache, proposal overlay,
or entity-traversal feature. The file changes are: the four
`docs/validation/tier4_graph_traversal_demand_*.md` artifacts; Ontos-generated metadata
(`Ontos_Context_Map.md`, `AGENTS.md`, the `ontos log` session record); and one standalone
**validation-evidence** script,
[`tests/validation/tier4_graph_traversal_demand_oracles.py`](../../tests/validation/tier4_graph_traversal_demand_oracles.py).
That script is **not** part of the `folio` package, implements no product feature, is
**not** collected by pytest (no `test_` prefix; it sits beside the repo's existing
validation tooling such as `tests/validation/build_corpus.py`), and imports only the
standard library — it exists solely to compute the gold oracles deterministically. No
`folio/` module, no product test, and no schema was created or edited. No graph projection,
command, cache, proposal overlay, or entity-traversal code was written. Explicitly out-of-scope items
(`folio graph query`, semantic retrieval, proposal overlays, structured-evidence migration,
entity nodes / FR-805, persistent graph files, incremental caching, graph databases,
MCP/agent integrations, communities/centrality) were neither implemented nor recommended for
implementation.

## Artifacts produced

| Artifact | Path |
|---|---|
| Report (this file) | [`tier4_graph_traversal_demand_report.md`](tier4_graph_traversal_demand_report.md) |
| Session log | [`tier4_graph_traversal_demand_session_log.md`](tier4_graph_traversal_demand_session_log.md) |
| Chat log | [`tier4_graph_traversal_demand_chat_log.md`](tier4_graph_traversal_demand_chat_log.md) |
| Prompt | [`tier4_graph_traversal_demand_prompt.md`](tier4_graph_traversal_demand_prompt.md) |
