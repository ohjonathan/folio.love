---
id: tier4_relation_capture_workflow_trace_report
title: "Tier 4 Relation-Capture Workflow Trace — Issue #92 Work Package A"
type: validation_report
status: complete
created: 2026-07-18
review_status: clean
depends_on:
  - tier4_real_corpus_graph_traversal_report
  - tier4_graph_traversal_demand_report
  - folio_ontology_architecture
---

# Tier 4 Relation-Capture Workflow Trace — Issue #92 Work Package A

> **Scope discipline.** This is a repository *discovery* trace (Issue #92 Work
> Package A). It contains **no** product, runtime, schema, or CLI changes and
> **no** corpus access. It does **not** decide Issue #92's exit criterion and
> does **not** authorize a relation-capture specification. Every code claim
> cites a repository-relative `path:line`.

## Executive answer

**Work Package A result: `AUTHORING PATH EXISTS BUT IS NOT ADOPTED`.**

The six real vaults contain zero `depends_on`/`draws_from` **not because the
software lacks a way to create those relations**, but because the two document
types that legally carry them — `analysis` and `deliverable` — are never
created in those vaults, and the one automatic dependency-relation producer was
**deliberately deferred to a future version**. The vaults stop at the
capture → extraction → entity/enrich pipeline stage (`entity`, `diagram`,
`interaction`, `evidence`, `correspondence` documents only); they never reach
the curated-Space stage where `depends_on`/`draws_from` are authored.

Concretely, three shipping writers *can* place these fields into canonical
frontmatter:

1. **`folio analysis init --depends-on <id> --draws-from <id>`** →
   [`create_analysis_document`](../../folio/analysis_docs.py) (analysis_docs.py:93-199, writes at :161/:163) — operator-driven, writes both fields.
2. **`folio digest <scope>`** → [`digest.py`](../../folio/digest.py) (digest.py:1096-1121 daily, :1333-1358 weekly, writes `draws_from` at :1112/:1349) — automatic, writes `draws_from` only.
3. **`folio links confirm` / `confirm-doc`** → [`_add_canonical_relationship`](../../folio/links.py) (links.py:505-536 → :420-439) — promotes a proposal into canonical frontmatter for any of the four `SUPPORTED_RELATIONS`, **but no producer ever emits a `depends_on`/`draws_from` proposal**, so this path is inert for the two target fields.

The only automatic relationship producer, `folio enrich`, is hard-limited to
`supersedes` (evidence notes) and `impacts` (interaction notes) —
[`_get_allowed_relations`](../../folio/enrich.py) (enrich.py:972-978) and the LLM
system prompt [`_RELATIONSHIP_EVAL_SYSTEM_PROMPT`](../../folio/pipeline/enrich_analysis.py)
(enrich_analysis.py:89-120). That is exactly why the real corpus shows only
`impacts` (10 edges) and `supersedes` (1 edge) populated and everything else at
zero. The `depends_on`/`draws_from` automatic pass is **documented as deferred
v2 work** contingent on analysis/deliverable notes entering the registry —
[`folio_enrich_spec.md`](../specs/folio_enrich_spec.md) (§5.2 line 156-157, §5.3 line
196-202) and [`Folio_Ontology_Architecture.md`](../architecture/Folio_Ontology_Architecture.md) (§6.4 line 494-499).

This finding does **not** show that dependency relations lack real demand. The
repository trace cannot observe operator demand at all; that question is
explicitly reserved for Work Packages B and C. Absence in six pre-curation
vaults is consistent with *both* "no demand" and "demand exists but the curated
stage was never reached," and this trace cannot distinguish them.

## Scope and governing evidence

- **Issue:** [#92](https://github.com/ohjonathan/folio.love/issues/92) — "Discovery: understand why curated Folio relations are absent in real engagements." Work Package **A** ("Repository workflow trace").
- **Governing merged evidence:** PR #89 (Graphify lessons), PR #90 (graph-traversal demand-validation package, `NOT EVALUATED`), PR #91 (real-corpus run, `NOT EVALUATED` — the source of the "0 dependency edges in six vaults" finding).
- **Predecessor reports:** [`tier4_real_corpus_graph_traversal_report.md`](tier4_real_corpus_graph_traversal_report.md), [`tier4_graph_traversal_demand_report.md`](tier4_graph_traversal_demand_report.md).
- **Repository state:** branch `docs/issue-92-relation-workflow-trace` cut from `origin/main` @ `2c8ad8e` (PR #91 merge); PRs #89/#90/#91 confirmed in ancestry.
- **Corpus:** not accessed. The "six vaults / ~10,000 docs / 0 `depends_on`+`draws_from`" facts are inherited verbatim from the sanitized, published PR #91 report.

## Methodology and searched surfaces

- **Read-only research agents (3), then independent orchestrator reconciliation.** Three parallel agents traced (A) schema/ontology/parser, (B) readers + writers, (C/D) documentation/templates/tests + a populated-relation control. The orchestrator then re-opened and read every decisive file first-hand; no conclusion below rests on an agent summary alone.
- **Searched surfaces:** `folio/**` (all 23 top-level modules + `pipeline/`, `output/`, `llm/`, `tracking/`), `tests/**`, `templates/**`, `scripts/**`, `tools/**`, `docs/architecture/**`, `docs/specs/**`, `docs/product/**`, `README.md`, `AGENTS.md`.
- **Techniques:** `rg` symbol/field search, direct implementation reads, and explicit negative searches (recorded per claim). Counts were never used as evidence without reading the matched implementation.
- **Distinguished** current shipping behavior from planned/deferred behavior and from Tier-4 spec/oracle-only constructs.
- **Framework note:** `.llm-dev/framework` is empty; `scripts/llm-dev doctor` **FAILS** ("framework checkout missing"). Recorded honestly; the framework was **not** downloaded/initialized. This trace is documentation-only and does not depend on the framework.

**Negative-search scope (representative, exact commands in the session log):**

- `rg -n "depends_on|draws_from|impacts|relates_to|supersedes|instantiates" templates/` → **no matches** (no relation placeholders in scaffolding templates).
- Same pattern on `folio/converter.py folio/ingest.py folio/context.py folio/setup.py folio/correspondence.py folio/defaults.py folio/naming.py folio/watch.py folio/preflight.py` → **no matches** (no capture/import/scaffold path seeds relations).
- `rg -n -e "reverse_edges|inbound|adjacency|networkx|def traverse|multi.?hop|def build_graph" folio/` → **no matches** (no reverse index / multi-hop traversal engine in the runtime).
- `rg -n "@graph.command" folio/cli.py` → only `status` and `doctor` (no `path`/`affected`/`explain`).
- `rg -n "BaseModel|pydantic|jsonschema" folio/` → **no matches** (relation model = module constants + one dataclass).

## Relation-lifecycle matrix

Legend: **W** = writer, **R** = reader, `path:line`. "None in scope" = searched and not found (scope in Methodology).

| Relation | Schema owner | Parser | Canonical writer(s) | Human authoring surface | Automatic writer | Proposal source | Promotion path | Validator | Runtime readers | Operator-facing workflow | Tests | Documentation | Real-use evidence (PR #91) | Gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `depends_on` | enrich_data.py:23 (`RELATIONSHIP_FIELDS`); links.py:21 (`SUPPORTED_RELATIONS`) | links.py:156 (`canonical_relationship_targets`) | analysis_docs.py:163; links.py:420 (inert) | `folio analysis init --depends-on` (cli.py:3724); manual YAML | **None** (proposer deferred) | **None in scope** (enrich.py:972 excludes it) | links.py:505 (unreachable — no proposal) | graph.py:71 (schema gate); graph.py:127 (staleness) | graph.py:127,154,212; enrich.py:1507 (`## Related`) | `folio analysis init`; hand-edit | test_analysis_docs.py:128 (scaffold); test_links_cli.py (synthetic proposal) | ontology §12.3 (836); enrich_spec §5.3; **not** in README how-to | **0 edges** | Carrier doc type (analysis/deliverable) never created; no auto producer; undocumented |
| `draws_from` | enrich_data.py:23; links.py:21 | links.py:156 | analysis_docs.py:161; **digest.py:1112/:1349**; links.py:420 (inert) | `folio analysis init --draws-from` (cli.py:3723); `folio digest`; manual YAML | **`folio digest`** (digest.py:1112) | **None in scope** (enrich.py:972 excludes it) | links.py:505 (unreachable) | graph.py:71; graph.py:127 (staleness) | graph.py:127,154,212; enrich.py:1507 | `folio analysis init`; `folio digest`; hand-edit | test_analysis_docs.py:128; test_digest.py; test_links_cli.py (synthetic) | ontology §12.3 (837); enrich_spec §5.3; README marks digest "planned" (844) | **0 edges** | Carrier doc types (analysis/digest) never created; README understates digest |
| `impacts` *(control)* | enrich_data.py:23; links.py:21 | links.py:156 | links.py:420 (via confirm); frontmatter.py:288 (preservation) | `folio links confirm`; manual YAML | **enrich** (enrich.py:972 → proposal → confirm) | enrich.py:828 (`producer="enrich"`) | links.py:505 (`confirm`/`confirm-doc`) | graph.py:71; validate_frontmatter.py:23 (required) | graph.py:154,212; enrich.py:1507; search.py:220 | `folio enrich` + `folio links confirm` | test_tier3_lifecycle.py; test_enrich*.py | README:26,428; ontology §6.2/§12.3 (841) | **10 edges** | none — full lifecycle ships |
| `supersedes` *(control)* | enrich_data.py:23,32 (singular); links.py:21 | links.py:156 | links.py:420 (scalar) | `folio links confirm`; manual YAML | **enrich** (enrich.py:972) | enrich.py:828 | links.py:505 | graph.py:71; enrich.py:981 (singular enforce) | graph.py:154,212; provenance.py:883,1506 | `folio enrich` + `folio links confirm` | test_tier3_lifecycle.py:299 | README:26,428; ontology §6.1/§12.3 (839) | **1 edge** | none — full lifecycle ships |
| `relates_to` | enrich_data.py:23 (**not** in links.py:21) | links.py:156 | frontmatter.py:386 (preservation only) | manual YAML only | None | **None** (not confirmable; links.py:191) | None (excluded from `SUPPORTED_RELATIONS`) | graph.py (read only) | graph.py:154,212; enrich.py:1507 | manual YAML only | None targeted | ontology §6.1/§12.3 (838); enrich_spec §5.3 ("too noisy for v1") | **0 edges** | No producer, no writer command; hand-edit only |
| `instantiates` | enrich_data.py:23 (**not** in links.py:21) | links.py:156 | frontmatter.py:386 (preservation only) | manual YAML only | None | **None** | None | graph.py (read only) | graph.py:154,212; enrich.py:1507 | manual YAML only | None targeted | ontology §6.4 (492) "deferred"; doc/code cardinality mismatch (see below) | **0 edges** | Deferred by design |

## Detailed `depends_on` trace (16 questions)

1. **Where defined?** `RELATIONSHIP_FIELDS` [enrich_data.py:23](../../folio/pipeline/enrich_data.py) (canonical field set) and `SUPPORTED_RELATIONS` [links.py:21](../../folio/links.py) (proposal-eligible subset). Human ontology: [ontology §6.1 line 455](../architecture/Folio_Ontology_Architecture.md), §12.3 line 836.
2. **Which document types may carry it?** `analysis`, `deliverable` (ontology §12.3 line 836; enrich_spec §5.3 line 182). Not evidence/interaction/entity/diagram.
3. **How parsed?** [`canonical_relationship_targets`](../../folio/links.py) (links.py:156-166) accepts scalar-or-list; low-level YAML via `registry._read_frontmatter` (registry.py:438).
4. **How validated?** Schema gate [graph.py:71-76](../../folio/graph.py) (`target_registered`, `supported_relation`); orphaned-target findings graph.py:263-275; input-staleness [graph.py:127-151](../../folio/graph.py). No *presence* requirement — it is optional (ontology §12.3 "No (L2+)"); a missing `depends_on` is not an error (only an L1→L2 promote *warning*, cli.py:3041-3048).
5. **Which code paths read it?** `graph_status`/`graph_doctor` (graph.py:154/:212), `_analysis_inputs_stale` (graph.py:127, reads it explicitly), `## Related` render [enrich.py:1507](../../folio/enrich.py). All outgoing-direction; no reverse index.
6. **Which code paths write it?** [`create_analysis_document`](../../folio/analysis_docs.py) (analysis_docs.py:163) from operator input; [`_add_canonical_relationship`](../../folio/links.py) (links.py:420) via `confirm` — but **no producer emits a `depends_on` proposal**, so confirm is unreachable for it.
7. **Can an operator create it without manually editing YAML?** **Yes** — `folio analysis init --depends-on <registry_id>` ([cli.py:3716-3758](../../folio/cli.py)). This is the only non-YAML path.
8. **Can an automated workflow create it?** **No.** No producer emits `depends_on`; digest writes only `draws_from`.
9. **Can a proposal contain it?** Structurally yes (`SUPPORTED_RELATIONS` includes it), but no producer generates one; the enrich proposer excludes it (enrich.py:972; enrich_analysis.py:94-99).
10. **Can a proposal be promoted to canonical frontmatter?** Yes, mechanically (links.py:420-439) — but there is nothing to promote (see 9).
11. **Do templates prompt for it?** **No.** `templates/` has no relation placeholders; scaffold body emits only a `## Related` comment ([analysis_docs.py:218](../../folio/analysis_docs.py)).
12. **Does command help explain it?** Minimally. `folio analysis init --depends-on` help = "Registry document ID to add to depends_on" ([cli.py:3724](../../folio/cli.py)); README does **not** document `analysis init` relation options, and README:26/:428-439 *misleadingly* implies `folio enrich` proposes `depends_on` (it does not).
13. **Do tests prove a complete write/read lifecycle?** Partially. [test_analysis_docs.py:128-147](../../tests/test_analysis_docs.py) writes+reads `depends_on` via the scaffold path with hand-supplied inputs; [test_links_cli.py](../../tests/test_links_cli.py) exercises confirm with a **synthetic** proposal. **No test drives `depends_on` through the real enrich pipeline** (it cannot — nothing proposes it).
14. **Are missing relations rejected, ignored, or optional?** **Optional.** Never rejected; L1→L2 promote emits a non-blocking warning only (cli.py:3041-3048).
15. **Any engagement-scoped workflow that depends on it?** Staleness detection ([graph.py:127](../../folio/graph.py)) uses `depends_on`+`draws_from` to flag stale analysis inputs — but this only fires once an analysis document with those fields exists.
16. **Is the relation system a validator without an adoption path?** For `depends_on` the reverse: an **authoring path exists** (analysis init) and validators exist (graph gate/doctor), but the **adoption** (operators creating analysis docs with these fields) is absent, and the **automatic** path is deferred.

## Detailed `draws_from` trace (16 questions)

Identical to `depends_on` except where noted:

- **(2) Carrier types:** `analysis`, `deliverable`, and the `analysis`/`digest` subtype produced by `folio digest`.
- **(6/8) Writers:** operator-driven [analysis_docs.py:161](../../folio/analysis_docs.py); **automatic** via [`folio digest`](../../folio/digest.py) (digest.py:1112 daily, :1349 weekly) — digest lists its eligible input IDs as `draws_from`. So `draws_from` **does** have a reachable automatic writer that `depends_on` lacks. Promotion path (links.py:420) is likewise inert (no producer).
- **(7) Non-YAML operator creation:** `folio analysis init --draws-from` (cli.py:3723) **and** `folio digest <scope>` ([cli.py:1896-1951](../../folio/cli.py) — a real registered command group).
- **(12) Docs:** README lists daily digest as "planned" (README:844) though `folio digest` is fully wired — an understatement that hides the one automatic `draws_from` writer.
- **(13) Tests:** [test_digest.py](../../tests/test_digest.py) proves digest writes+reads canonical `draws_from`; scaffold and synthetic-proposal tests as for `depends_on`.

**Why `draws_from` is still 0 in the six vaults:** the vaults contain **0 digest documents** and **0 analysis documents** (PR #91 report: "digest documents 0"; document types are entity/diagram/interaction/evidence/correspondence only). Both of `draws_from`'s writers require doc types the vaults never produced.

## Populated-relation control comparison (`impacts`, `supersedes`)

The controls answer "why can a relation appear in real data where the target fields cannot?"

- **`impacts` (10 edges) and `supersedes` (1 edge)** are the only relations the automatic producer is allowed to emit: [`_get_allowed_relations`](../../folio/enrich.py) returns `["supersedes"]` for evidence and `["impacts"]` for interaction (enrich.py:972-978); the LLM prompt allows only `"supersedes|impacts"` ([enrich_analysis.py:94-99](../../folio/pipeline/enrich_analysis.py)); a defense-in-depth filter drops anything else (enrich.py:684).
- Their **full lifecycle ships and runs inside the pipeline the vaults executed**: `folio enrich` writes proposals into `_llm_metadata.enrich…proposals` ([enrich.py:828](../../folio/enrich.py)) → `folio links confirm`/`confirm-doc` promotes them to canonical frontmatter via [`_add_canonical_relationship`](../../folio/links.py) (links.py:420-439). `impacts` is additionally *required* on interactions (ontology §12.3 line 841; [validate_frontmatter.py:23](../../tests/validation/validate_frontmatter.py)), and is preserved across reconversion ([frontmatter.py:288](../../folio/output/frontmatter.py)).
- **The equivalent path is absent for `depends_on`/`draws_from`:** there is no producer, so the `enrich → links review → confirm` lifecycle that populated `impacts`/`supersedes` simply does not exist for the dependency relations. The design rationale is explicit: *"there are no registry-managed analysis or deliverable notes yet to support a high-signal `depends_on` / `draws_from` pass"* (enrich_spec §5.3 line 196-198); *"`depends_on` and `draws_from` provenance remains v2 work when analysis and deliverable notes enter the registry"* (ontology §6.4 line 497-499).

**Control conclusion:** relations populate in real data exactly when (a) their carrier doc type exists in the vault and (b) an automatic producer for them runs. `impacts`/`supersedes` satisfy both; `depends_on`/`draws_from` satisfy neither in the six pre-curation vaults.

## Root-cause classifications

### `depends_on`
- **Primary: `WORKFLOW ADOPTION GAP`** (confidence: **high**). The `folio analysis init --depends-on` writer and the graph validators exist and are reachable, but the `analysis`/`deliverable` doc types that carry the field are never created in the pre-curation vaults, so the writer is never invoked.
- **Contributing: `WRITER PRESENT BUT UNREACHABLE`** (automatic path; high) — the promotion writer (links.py:420) supports it, but no producer emits proposals (enrich.py:972; deferral in enrich_spec §5.3), so the automatic route is inert.
- **Contributing: `TEMPLATE GAP` / `WRITER PRESENT BUT UNDOCUMENTED`** (high) — no template prompts it, and README omits the `analysis init` relation options while misstating that enrich proposes it. **`MANUAL-YAML-ONLY` does _not_ apply to `depends_on` in general**: `folio analysis init --depends-on` ([analysis_docs.py:163](../../folio/analysis_docs.py)) writes it into canonical frontmatter with **no YAML editing**. `MANUAL-YAML-ONLY` is narrowed to the **`deliverable` carrier type only**, for which no dedicated CLI creation command was found (see Limitations); the `analysis` carrier type has a CLI authoring surface.
- **`REAL-DEMAND UNKNOWN`** is preserved (see decision boundary).
- **Not** `WRITER ABSENT` (writer exists) and **not** `SCHEMA OR VALIDATION BLOCKER` (schema/parser/validators all accept it).

**Evidence:** analysis_docs.py:93-199; cli.py:3716-3758; links.py:420-439; enrich.py:972-978; enrich_spec §5.3; ontology §6.4/§12.3. **Counterevidence:** `SUPPORTED_RELATIONS` includes `depends_on` and tests prove the confirm path *can* write it (test_links_cli.py) — i.e. the machinery is deliberately ready, strengthening "adoption gap / deferral" over "absent." **Falsifier:** a real vault that contains `analysis`/`deliverable` documents yet still shows empty `depends_on`, or discovery of a shipping producer that emits `depends_on` proposals.

### `draws_from`
- **Primary: `WORKFLOW ADOPTION GAP`** (confidence: **high**). Same as `depends_on`, but note `draws_from` has an *automatic* writer (`folio digest`, digest.py:1112) in addition to `analysis init`; its absence is explained by **0 digests and 0 analysis docs** in the vaults, not by a missing writer.
- **Contributing: `TEMPLATE GAP` / `WRITER PRESENT BUT UNDOCUMENTED`** (high) — no template prompts it; README marks the digest command "planned" (README:844) despite it being wired, hiding the one automatic writer.
- **Contributing: `WRITER PRESENT BUT UNREACHABLE`** (automatic *proposal* path only; high) — the enrich-proposal route is inert as for `depends_on`; this does not apply to the digest route, which is reachable.
- **`REAL-DEMAND UNKNOWN`** preserved. **Not** `WRITER ABSENT`, **not** `SCHEMA/VALIDATION BLOCKER`.

**Evidence:** digest.py:1096-1121/:1333-1358; cli.py:1896-1951; analysis_docs.py:161; enrich.py:972-978; README:844. **Counterevidence:** a *reachable automatic* writer exists (digest), so "unreachable/absent" is too strong for `draws_from` in general — the correct frame is non-adoption of the digest/analysis stages. **Falsifier:** a real vault that ran `folio digest` yet lacks `draws_from`, or evidence the digest command is not operator-reachable in the shipped distribution.

## Repository gaps (documentation-quality findings, not implementation authorization)

1. **README/reality mismatch:** README:26 and :428-439 state `folio enrich` "proposes" all four relations (`supersedes`, `impacts`, `draws_from`, `depends_on`); in fact enrich proposes only `supersedes`/`impacts` (enrich.py:972). *Do not fix in this run (out of scope); recorded for WP D.*
2. **Undocumented authoring path:** `folio analysis init --depends-on/--draws-from` is the only non-YAML authoring route for these fields yet is absent from README.
3. **Stale roadmap:** README:844 marks `folio digest` (and `folio search`) "planned," though both are registered commands (cli.py:1896, cli.py:2750).
4. **Multiple copies of the six-field tuple** (enrich_data.py:23 canonical; graph.py:20; cli.py:119; cli.py:3037) risk drift; only links.py/enrich.py import the canonical constant.
5. **Doc/code cardinality mismatch for `instantiates`:** ontology §12.3 (line 840) types it scalar `id`, but code would treat it as a list (only `supersedes` is in `_SINGULAR_RELATIONSHIP_FIELDS`, enrich_data.py:32). Latent — `instantiates` is deferred.
6. **`relates_to`/`instantiates` are second-class:** canonical/readable but excluded from `SUPPORTED_RELATIONS` (links.py:191) with no producer and no writer command — hand-edit only.

## Implications for Issue #92

- The prerequisite finding for graph traversal (PR #89/#90/#91) is not blocked by a missing *capability* to author `depends_on`/`draws_from`; it is blocked by **non-adoption of the curated-Space authoring stage** plus a **deliberately deferred automatic pass**.
- Issue #92's Research Question 3 ("intended to be human-authored, automatically proposed, or promoted?") is answered by the repository: **human-authored today** (`analysis init` / manual YAML), with `draws_from` *also* auto-writable by digest; the automatic *proposal* pass is explicitly deferred to v2.
- Issue #92's Research Question 4 ("which writer/template/command is supposed to create these?") is answered: `folio analysis init` (both), `folio digest` (`draws_from`), and — for the deferred future — an enrich `depends_on`/`draws_from` producer that does not yet exist.
- Issue #92's Research Question 5 ("missing tooling, guidance, friction, schema mismatch, or demand?") is **partially** answered: **not** schema mismatch, **not** absent tooling; it is a combination of **deferred automation + non-adoption + weak discoverability**. Whether the remaining driver is *friction*, *guidance*, or *demand* is **not decidable from the repository** and is the WP B/C question.

## Work Package B/C evidence plan (the smallest next experiment)

Work Package A can frame, but not run, the demand experiment. The smallest evidence-producing next step:

1. **Collect 10–15 real, attributable, recurring operator questions** (WP B). Sources: consulting operators who carry engagements **past** capture/extraction into synthesis and deliverables (the stage where `analysis`/`deliverable` docs would exist). Capture who asked, and recurrence signal. **Do not** infer questions or recurrence from document contents; inferred candidates cannot satisfy the gate (per PR #90/#91 rules).
2. **Observe current-workflow answers** for each question (WP C): tool(s) used, number of steps, elapsed time, ambiguity encountered, wrong-direction risk, scope-leakage risk, and whether the answer already exists elsewhere (deck, diagram, memory).
3. **Repository finding these observations test:** whether the *existing but unadopted* authoring paths (`folio analysis init`, `folio digest`, manual frontmatter) go unused because of **(a) absent demand, (b) workflow friction/curation burden, or (c) discoverability** — the three drivers WP A cannot separate.
4. **Result that would support a relation-capture specification:** a threshold count (operator-set) of recurring, decision-relevant dependency/provenance questions that map onto `depends_on`/`draws_from`, **and** current workflows shown to be materially awkward.
5. **Result that would support `NO-GO`:** current workflows shown adequate, curation burden unacceptable, or the questions do not recur.
6. **Missing evidence that preserves `NOT EVALUATED`:** operator questions or the required authorization remain unavailable.

This frames the experiment only; it does not design the feature.

## Explicit decision boundary

- This report yields **one Work Package A result** (`AUTHORING PATH EXISTS BUT IS NOT ADOPTED`). It is **not** Issue #92's exit criterion.
- It does **not** declare `AUTHORIZE RELATION-CAPTURE SPEC`, `NO-GO`, or `NOT EVALUATED` for the issue — those require WP B and C.
- It does **not** claim real demand exists or does not exist.
- No product/runtime/schema/CLI change was made; no relation was backfilled; no corpus was accessed. **Issue #92 remains open.**

## Limitations and unresolved questions

- **Demand is unobservable from the repository.** The single largest limitation: this trace establishes *capability and design intent*, never *operator need*.
- **Corpus not re-inspected.** The "0 in six vaults" and doc-type distribution are inherited from the sanitized PR #91 report, not re-measured here.
- **`folio digest` distribution reachability.** Confirmed as a registered CLI command (cli.py:1896) that writes `draws_from`; whether operators actually run it in the field is a WP C observation, not a repo fact.
- **`deliverable` creation path.** `deliverable` is an ontology carrier type for both fields (§12.3), and appears in `engagement_types` (cli.py:3027), but no dedicated `deliverable`-creation command was found; `analysis init` covers the analysis subtypes. Whether deliverables are authored purely by hand is unresolved.
- **Historical rationale depth.** The fullest design-intent narrative lives in `docs/archive/reviews/pr-d-phase-b/*`; only the load-bearing specs (ontology §6.4, enrich_spec §5.3) were read in full here.

## Work Package A result

### `AUTHORING PATH EXISTS BUT IS NOT ADOPTED`

Writers for `depends_on` and `draws_from` exist and are reachable, but the
document types that carry them are not created in the observed vaults, the
automatic dependency-relation producer is deferred by design, and the paths are
weakly discoverable. This is a Work Package A result only; **Issue #92 remains
open for Work Packages B and C**, which must determine whether the non-adoption
reflects absent demand, workflow friction, or discoverability.

## No runtime implementation performed

No relation-capture producer, graph projection/runtime, CLI command, schema,
cache, template, proposal overlay, or MCP integration was built or modified.
This run produced documentation and Ontos-generated metadata only.
