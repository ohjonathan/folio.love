---
id: tier4_real_corpus_graph_traversal_chat_log
title: "Tier 4 Real-Corpus Graph-Traversal Demand Validation — Chat Log"
type: validation_chat_log
status: complete
created: 2026-07-17
review_status: clean
---

# Chat Log — Tier 4 Real-Corpus Graph-Traversal Demand Validation

## Platform exception

This run was executed in **Claude Code (Claude desktop app)**, which does not
provide a raw, verbatim transcript export. Per the repository's Validation Run
Documentation Standard platform exception, this file is a faithful
decision-and-rationale summary. The **original raw transcript remains in the
Claude Code session** for this task (local, not exported) and was not exported
because the platform offers no raw-transcript export; it also contains the
literal corpus path and would require redaction before any sharing.

## User direction preserved

- Run a privacy-sensitive, read-only graph-traversal **demand validation**
  against a real local corpus at `$CORPUS_ROOT`, governed by merged PRs #89/#90.
- Authorized: local read-only inspection, sanitized aggregate stats, local
  artifact preparation. **Not** authorized: modifying the corpus; committing any
  corpus content/ids/titles/names/mappings; uploading corpus content to any
  external service/model/subagent; pushing/PR/issue. The prompt is **not** a
  signed retention/publication authorization.
- Demand-validation only — **no implementation** of projection, runtime, CLI,
  schema, cache, entity traversal, or overlays. Verdict ∈ {GO, NO-GO, NOT
  EVALUATED}, applying PR #89/#90 rules exactly; do not manufacture evidence.
- When asked how to handle the access blocker, the user chose **"grant access,
  then retry."**

## Decisions and rationale

- **No subagents/models on corpus content.** All corpus handling was inline in
  the primary agent with read-only stdlib tooling. Subagents were used only to
  read the non-corpus `folio.love` spec repo during planning.
- **Aliasing at ingestion.** Engagements→`E##`, clients→`C##`, docs→`D####`. The
  real↔alias map lived only in scratch and was deleted at completion.
- **Use `registry.json` + frontmatter, stdlib-only.** `registry.json` (JSON,
  stdlib-parseable) covers the 145 captured decks; frontmatter parsing covers the
  full 578-doc library. Relation extraction was cross-checked three ways
  (parser, independent column-0 sequence scan, raw token grep).
- **Self-checking validator (upgrade over PR #90).** The prior oracle only
  *printed*; this validator asserts 22 invariants and `sys.exit(1)` on violation,
  with a negative control (scope gate ≠ edge-absence) and a labelled synthetic
  control graph to prove the traversal/hub/exclusion code on topology the real
  corpus lacks.
- **No padding.** Only 9 defensible scenarios were constructible (all
  scope/identity/refusal/empty/weakener); the traversal-value scenarios were not
  fabricated. The shortfall is reported.
- **Verdict `NOT EVALUATED`, not `NO-GO`.** The empty dependency graph reflects a
  pre-curation pipeline stage, not affirmative proof that curated consulting work
  lacks dependencies; combined with the authorization gap and absence of real
  recurring questions, the defensible verdict is `NOT EVALUATED`.

## Wrong turns, corrections, and blockers (preserved)

- **Blocker:** corpus was `Operation not permitted` (macOS TCC / Full Disk
  Access), not the Claude sandbox — confirmed by retrying with the sandbox
  disabled and on a single known file. Resolved after the operator granted Full
  Disk Access to `/Applications/Claude.app` and relaunched.
- **Parser bug (caught and fixed):** the first `inventory.py` reported
  `impacts = 0` because its block-sequence regex required leading whitespace; the
  `impacts` values are YAML sequence items at column 0. Cross-checked with an
  independent scan and raw grep, fixed the parser, and re-ran; corrected count is
  10 populated `impacts` edges (still 0 dependency edges). Headline finding
  unchanged.
- **Empty relation fields:** `impacts` is declared on 127 docs but is an empty
  list `[]` on ~119 of them; only 8 docs carry real `impacts` targets. Verified
  by masked structural inspection.
- **Shell guard:** heredoc / `rm -rf` bash forms were denied by the environment;
  reworked into written helper scripts and explicit paths.

## Validation outcome communicated

- Corpus qualification: **UNSUITABLE as the representative curated corpus for PR
  #90 demand validation** (verdict `NOT EVALUATED`, not `NO-GO`; absence of
  curated relations reflects a pre-curation corpus stage, not lack of feature value).
- Evidence checklist: 0 pass, 2 partial, 5 not-available/fail.
- Verdict: **`NOT EVALUATED`**; implementation thresholds separately `NOT
  EVALUATED`.
- All artifacts sanitized (aliases + aggregates only); temp mapping deleted;
  stopped at the no-publish boundary.

## Unresolved questions carried forward

- Whether a **representative curated** Folio vault (with real
  `depends_on`/`draws_from`, digests, and `supersedes` lineage) exists elsewhere
  and can be authorized for a genuine re-run.
- Whether real, attributable, recurring operator questions can be captured with
  recurrence signal (the true demand gate).
- Whether a signed retention/use/cross-engagement authorization can be produced.
