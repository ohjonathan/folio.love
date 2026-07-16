---
id: tier1_v1_6_0_claude_falsification_followup_prompt
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 Claude falsification follow-up prompt

**Run date:** 2026-07-16
**Branch:** `codex/folio-latest-model-policy-v1-6-0`
**Pull request:** #88

## User task

> Review Claude's falsification feedback on PR #88 and address findings where
> applicable.

Review source:
`https://github.com/ohjonathan/folio.love/pull/88#pullrequestreview-4714438046`

## Execution constraints

- Reproduce and adjudicate every unresolved finding rather than accepting or
  rejecting it on reviewer authority alone.
- Preserve the user-approved v1.6 contract: graceful non-LLM conversion is the
  default and strict LLM readiness is opt-in through `--require-llm`.
- Preserve explicit configured model IDs; never substitute one silently.
- Use primary provider documentation for model-lifecycle claims.
- Add direct regressions for every applicable defect and migration hazard.
- Produce the mandatory validation report, session log, chat log, and prompt.
- Push corrections to the existing draft PR for maintainer review. Do not
  merge, tag, publish, or close issue #82.
- Never write or commit provider credentials.
