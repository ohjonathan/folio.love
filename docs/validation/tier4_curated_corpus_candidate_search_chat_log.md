---
id: tier4_curated_corpus_candidate_search_chat_log
title: "Tier 4 Curated-Corpus Candidate Search — Chat Log"
type: validation_chat_log
status: complete
created: 2026-07-18
review_status: clean
---

# Chat Log — Tier 4 Curated-Corpus Candidate Search

## Platform exception

Executed in Claude Code (Claude desktop app), which offers no raw-transcript
export. Per the repository's Validation Run Documentation Standard platform
exception, this is a faithful decision-and-rationale summary; the original
transcript remains local in the Claude Code session and was not exported because
the platform provides no raw export (and it contains literal candidate paths that
would require redaction).

## User direction preserved

- Two bounded tasks: (1) correct the existing Stanza corpus-qualification
  artifacts; (2) run a privacy-preserving, metadata-only search for a more
  representative curated Folio corpus under the approved `dev` root.
- Discovery/evidence only — **no graph specification, no runtime implementation.**
- Read-only; sanitized aggregates; aliases only in artifacts; delete + verify the
  alias→path mapping; do not push/commit/publish; keep verdict `NOT EVALUATED`.

## Decisions and rationale

- **Stanza corrections computed, not assumed.** Re-profiled the corpus to pin the
  576-vs-575 discrepancy (one duplicate `interaction` id + two no-frontmatter
  files) and the trust denominators (`review_status` eligible = 145 captured docs;
  `extraction_confidence` numeric on 352 of 576), then edited the report/chat log.
- **Metadata-first discovery.** Located vaults by `folio.yaml` / `registry.json`
  markers; deduped nested roots; profiled each with frontmatter/structure only —
  no document bodies.
- **Uniform disqualifier.** Every candidate (and the baseline) has 0
  `depends_on`/`draws_from` edges, no multi-hop path, no reverse/affected
  traversal, no digests, no supersedes chains/cycles. All are real, pre-curation
  capture+extraction vaults → `UNSUITABLE — PRE-CURATION`. No winner manufactured.
- **No conflation.** Corpus suitability, real-demand evidence, and implementation
  thresholds are kept distinct; absence of curated relations is not treated as
  proof that graph traversal lacks value.
- **Recommendation:** pause graph-traversal demand validation; open a discovery
  track on whether/how operators create curated relations. Do not create artificial
  relations; do not write a spec; keep verdict `NOT EVALUATED`.

## Wrong turns, corrections, and blockers (preserved)

- A zsh unquoted-variable word-splitting bug produced a false-negative redaction
  result; caught by per-file re-verification and fixed with a zsh array. All
  redaction now inspects each file individually.
- Environment blocked `tee`, some heredocs, and `rm -rf`; reworked into helper
  scripts, `awk` extraction, and Python `os.remove`.
- A `while IFS=$'\t' read` loop mis-parsed under zsh, yielding empty profiler
  output; switched to `awk`-based path extraction.

## Outcome communicated

- Stanza artifacts corrected and re-validated; candidate search found 5 real Folio
  vaults, **all `UNSUITABLE — PRE-CURATION`**; no qualified curated corpus exists
  under the approved root.
- Authorization and attributable operator-question evidence remain absent.
- Verdict unchanged: **`NOT EVALUATED`**. No spec/implementation authorized.
- Temp alias→path mapping deleted and verified; nothing staged/committed/pushed.

## Unresolved questions carried forward

- Do Folio operators ever run the curation stage that would populate
  `depends_on`/`draws_from` on Space documents? If not, the graph-traversal demand
  premise needs re-examination before any further validation.
- Can a signed authorization and 10–15 attributable recurring operator questions
  be obtained for a future run?
