---
id: log_20260718_tier4-real-corpus-candidate-search-closeout
type: log
status: active
event_type: exploration
source: claude-code
branch: docs/tier4-real-corpus-graph-traversal-demand
created: '2026-07-18'
---

# tier4-real-corpus-candidate-search-closeout

## Objective

Publish the completed, sanitized real-corpus Tier-4 graph-traversal demand
validation and the broader curated-corpus candidate search as a draft PR, and
open the follow-on discovery track. Governed by merged PR #89 (`graphify_lessons`)
and PR #90 (demand-gate package). Read-only, privacy-preserving; no corpus content
published.

## Findings

- **Real-corpus qualification (CAND-00 baseline):** real Folio corpus but
  pre-curation (capture + entity/diagram extraction). 578 md → 576 with
  frontmatter → 575 unique nodes (1 duplicate canonical id). `depends_on` /
  `draws_from` / `relates_to` / `instantiates` = 0; only `impacts` 10 (Time→Space
  bridge) + `supersedes` 1; 0 digests; trust real (117 flagged / 28 clean,
  eligible 145). Demand verdict `NOT EVALUATED`.
- **Candidate search:** 5 additional real Folio vaults (CAND-01…CAND-05) inspected
  under the approved search root; ~10k docs total. **Every candidate
  `UNSUITABLE — PRE-CURATION` (0 dependency edges, no multi-hop path, no
  reverse/affected traversal, no digests).** No qualified curated corpus exists
  locally.
- **Evidence checklist:** 0 pass / 2 partial / 1 fail / 4 unavailable.
  Authorization and attributable recurring-operator-question evidence are absent.
- **Method integrity:** self-checking validator 22/22 invariants, deterministic,
  exit 0; tampered-fixture negative test exits 1; full suite `2438 passed,
  5 skipped`; per-file redaction clean; all evidence sanitized/aggregate-only.
- **Review:** external review verdict "ship it" with one low-severity fixture-scope
  finding, addressed by labeling `aggregate` (corpus) vs `nodes`/`edges` (resolved
  subset) and adding a reconciliation invariant.

## Conclusions

- The demand verdict is `NOT EVALUATED` — **not** a `NO-GO`, and **not** evidence
  that graph traversal lacks value. The prerequisite curated dependency relations
  are simply not created or retained in the inspected workflows.
- No graph specification, runtime, schema, or product behavior was created or
  changed. No implementation is authorized.

## Next Steps

- Merge draft PR #91 (sanitized findings) and pursue discovery issue #92 —
  understand why curated `depends_on` / `draws_from` relations are absent in real
  engagements (repository workflow trace → operator-question collection →
  current-workflow observation → minimal relation-capture hypothesis).
- A relation-capture specification, if later authorized, must precede any
  implementation; graph traversal stays downstream until real curated topology,
  recurring-question demand, and authorization all exist.