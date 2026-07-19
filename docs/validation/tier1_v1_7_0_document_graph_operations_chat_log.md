# Tier-1 Chat Log — Folio v1.7.0 document graph operations

## Platform exception summary

| Field | Value |
|---|---|
| Platform | Claude Code (single orchestrated agent session) |
| Raw transcript exportable as a file? | No — the harness does not expose a raw-transcript file export |
| Substitute | This decision-and-rationale summary (per AGENTS.md "Validation Run Documentation Standard" platform exception) |
| Where the raw transcript is preserved | In the Claude Code session transcript for this run (and the workflow/subagent transcripts under the session's `subagents/workflows/` and `tasks/` directories) |
| Why export was not possible | The platform provides no user-facing raw-transcript file export; edited summaries must not be labeled as raw transcripts |

This file is an honest edited summary, not a raw transcript.

## Condensed interaction trace

1. **Framing.** Single controlling prompt authorized completing the entire
   v1.7.0 document-graph release in one orchestrated run, with the product
   direction frozen (PR #89) and Tier-4 demand explicitly accepted as an open
   risk (NOT EVALUATED, Issue #92). No interview; no demand re-validation.
2. **Exploration.** Parallel read-only exploration established the release is
   greenfield (all four controlling artifacts absent; version 1.6.0; framework
   submodule uninitialized) and extracted the 14 frozen oracle scenarios as the
   correctness contract.
3. **Design.** Spec v1.0 authored, then an independent four-lens B.1 review
   (isolated Claude-family sessions) returned convergent "Request changes"
   findings — all spec-wording ambiguities where the intended implementation was
   already deterministic. Consolidated into spec v1.1 §13; B.3 approved.
4. **Implementation.** Three focused modules + doctor finding + CLI + version
   bump. Every one of the 14 gold scenarios verified against a scratch corpus
   before formal tests.
5. **Adversarial implementation review (the high-value moment).** A four-lens
   D.2 review found four real boundary defects the 14 gold scenarios could not
   catch: a digest endpoint wrongly filtered as transit; scope classification
   not reading client/engagement from frontmatter (a stale-registry cross-client
   disclosure path); an `affected` exclusion double-count; and a corrupt-registry
   crash. All four were fixed and pinned with regression tests; the full suite
   went from 2477 to 2481 passing.
6. **Honesty checkpoint.** The review lenses ran on the author's own Claude
   family because external providers were policy-blocked and glm absent — so
   strict-P3 cross-provider diversity was genuinely not achieved. Rather than
   overstate, the manifest exception, blockage evidence, and `verify-lifecycle`
   status all record the run as provider-limited and uncertified; maintainer PR
   review is the gate.

## Notes / dead ends

- Initial `graph_fixtures.nid()` assumed unique short labels; the two context
  docs both end in `engagement`, so `nid()` was changed to disambiguate by the
  active engagement.
- `graph doctor <scope>` uses a legacy path-prefix scope, not client/engagement,
  so the supersedes-cycle finding surfaces under the whole-library / path-prefix
  doctor scope (verified with `doctor --json`).
- First manifest draft used `blockage_category: workspace_policy` (not in the
  schema enum) and placeholder hashes; corrected to `provider_policy` + the real
  blockage sha256, and a `self_review_caveats` entry was added for the
  author/D.3-consolidator overlap.
