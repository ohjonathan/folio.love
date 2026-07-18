---
id: log_20260718_issue-92-relation-workflow-trace
type: log
status: active
event_type: exploration
source: claude-code
branch: docs/issue-92-relation-workflow-trace
created: '2026-07-18'
---

# issue-92-relation-workflow-trace

## Objective

Issue #92 Work Package A — repository workflow trace. Determine why six real
Folio vaults contain zero usable `depends_on`/`draws_from` relationships, tracing
the full canonical-relation lifecycle (schema → authoring surface → writer →
persistence → validation → proposal/promotion → reader → operator use).
Discovery evidence only: no relation-capture or graph-traversal implementation,
no schema/CLI changes, no corpus access.

## Findings

- **Both target fields have shipping writers.** `folio analysis init
  --depends-on/--draws-from` (`folio/analysis_docs.py:93`, `folio/cli.py:3716`)
  writes both directly; `folio digest` (`folio/digest.py:1112`, `folio/cli.py:1896`)
  automatically writes `draws_from`; the `folio links confirm` promotion path
  (`folio/links.py:420`) supports all four `SUPPORTED_RELATIONS`.
- **No automatic producer emits the dependency relations.** The only automatic
  relationship proposer, `folio enrich`, is hard-limited to `supersedes`
  (evidence) and `impacts` (interaction) — `_get_allowed_relations`
  (`folio/enrich.py:972`) and `_RELATIONSHIP_EVAL_SYSTEM_PROMPT`
  (`folio/pipeline/enrich_analysis.py:89`). The `depends_on`/`draws_from`
  auto-pass is deferred to v2 by design (`docs/specs/folio_enrich_spec.md` §5.3;
  `docs/architecture/Folio_Ontology_Architecture.md` §6.4).
- **Control comparison:** `impacts` (10 edges) and `supersedes` (1 edge) populate
  in real data because their producer runs in the capture/enrich pipeline the
  vaults executed and their carrier doc types (interaction/evidence) exist there.
  `depends_on`/`draws_from` require `analysis`/`deliverable`/`digest` doc types
  that the pre-curation vaults never created (0 of each).
- Repository gaps (documentation-quality, not fixed here): README misstates that
  `enrich` proposes all four relations; `analysis init` relation options are
  undocumented; README marks the wired `digest` command "planned."

## Conclusions

**Work Package A result: `AUTHORING PATH EXISTS BUT IS NOT ADOPTED`.** Writers
exist and are reachable, but the carrier doc types are never created in the
observed vaults and the automatic dependency-relation pass is deferred. This is
**not** proof of absent demand — demand is unobservable from the repository and
is reserved for Work Packages B and C. Issue #92 remains open.

## Next Steps

Work Package B: collect 10–15 real, attributable, recurring operator questions
(no inference from document contents). Work Package C: observe how operators
answer them today (tools, steps, time, ambiguity). Those observations test
whether the existing unadopted authoring paths go unused because of absent
demand, workflow friction, or discoverability — the drivers WP A cannot separate.
See `docs/validation/tier4_relation_capture_workflow_trace_report.md`.