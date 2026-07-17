---
id: tier1_v1_6_0_consolidated_falsification_followup_prompt
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 consolidated falsification follow-up prompt

**Run date:** 2026-07-16
**Branch:** `codex/folio-latest-model-policy-v1-6-0`
**Pull request:** #88

## User task

> Review `https://github.com/ohjonathan/folio.love/pull/88#issuecomment-4998300561`
> and address all the issues raised.

## Execution constraints

- Reproduce and address every blocking, non-blocking, isolation, and evidence
  item in the consolidated comment.
- Preserve explicit configured model IDs and graceful default LLM degradation.
- Use official provider sources for lifecycle, request-shape, and SDK claims.
- Add direct regressions for model policy, env-record safety and repair, doctor
  JSON, v1.5 configuration loading, and PDF batch isolation.
- Produce this run's report, session log, chat log, and prompt.
- Update and push the existing draft PR for maintainer review; do not merge,
  release, publish, or close issue #82.
- Never create or commit provider credentials.
