---
id: tier1_v1_6_0_model_policy_setup_preflight_chat_log
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 validation chat-log record

**Run date:** 2026-07-15
**Platform:** Codex desktop
**Raw transcript location:** the Codex desktop task containing this run
**Export status:** unavailable from this platform session

## Platform exception

Codex desktop does not expose a task-transcript export tool to the agent. The
raw human–AI conversation remains preserved in the desktop task and is the
ground truth. In accordance with the repository's platform exception, this file
is a decision-and-rationale summary rather than an invented or edited
transcript. It intentionally preserves corrections, failed approaches, and user
direction that materially shaped the run.

## User direction preserved from the task

1. The user asked to inspect all open Folio issues and determine how to address
   them.
2. The user approved a two-release plan: v1.5.2 for #83/#84, followed by v1.6.0
   for #82.
3. The user required implementation of the complete plan, including doctor,
   setup, automatic preflight, gateway safety, env-file cohorts, model policy,
   PPTX packaging, and the full validation matrix.
4. The user explicitly required review through a PR rather than direct merge.
5. When asked to authorize the framework's provider-limited review exception,
   the user answered, “Yes, please go.”
6. The user then made the operating instruction unambiguous: “Stop asking and
   get this done. Go.” No further nonessential confirmation was requested.

## Decisions and rationale

### Keep one v1.6.0 design

Model defaults, setup, doctor, CLI preflight, enterprise credential routing,
and PPTX extraction were treated as one reliability boundary. Splitting them
would allow setup to publish a profile the runtime could interpret differently.

### Preserve graceful conversion by default

Optional LLM failure chooses `skip`, suppresses all downstream provider work,
and leaves visible degraded output. Strict failure is opt-in through
`--require-llm` and happens before output. This retains the approved Folio
product behavior while making automation deterministic.

### Never mix credential cohorts

A process-environment API key selects the complete process cohort for a
profile. An env-file gateway URL is not mixed with it. This prevents enterprise
credentials from being paired with an endpoint that came from a different
source and makes explicit gateway failures fail closed.

### Never substitute models silently

The dated policy supplies defaults and warnings. Provider listing may suggest
up to three IDs, but the exact configured ID is never rewritten. The user or
maintainer remains responsible for model changes.

### Reuse the preflight result

The preflight report privately carries frozen provider clients for the selected
primary and usable fallbacks. Conversion, diagram extraction, deeper analysis,
interaction analysis, and entity resolution reuse those clients, enabling the
one-probe and zero-post-skip-call guarantees.

### Treat provider-limited review honestly

Tenant policy prohibited transmitting the repository to configured third-party
review families. After explicit user authorization, isolated same-provider
reviews were used as warning-only fallback evidence. All artifacts say
`canonical_p3_evidence: false`; maintainer review of the draft PR is retained as
the human gate.

## Wrong turns and corrections

- The first full suite attempted two PowerPoint staging writes under the real
  home directory. These were environmental fixture failures, not ignored: the
  tests were corrected to use their temporary directories.
- A Tier-3 lifecycle fixture mocked downstream LLM analysis but not the new CLI
  preflight boundary. It produced correctly degraded output and then failed its
  legacy wikilink assertion. The fixture now isolates preflight explicitly.
- The first Python 3.10 run exposed an unconditional `tomllib` import in a new
  packaging test. A `tomli` fallback fixed collection, followed by a complete
  green rerun.
- The clean-wheel script initially lacked the local `build` module. The build
  tool was installed, and the identical clean-wheel/PPTX smoke then passed. Its
  final corrected-tree rerun also encountered sandbox DNS while resolving the
  isolated `wheel` dependency; the approved network-enabled rerun passed.
- The first aggregate final gate then exposed a host-interpreter ambiguity: the
  wheel script chose an unprepared Homebrew interpreter when `PYTHON` was not
  supplied. The script now defaults to the prepared project interpreter and
  validates that it exists. The direct smoke and all 20 gates passed afterward.
- The first draft-PR CI run failed five mocked-conversion tests on Linux because
  the runner had no Office renderer and the new preflight stopped before their
  retry/output assertions. Those fixtures now isolate the command preflight;
  the exact failures pass on all three supported Python versions and the full
  local suite is green. Production fail-fast behavior was not relaxed.
- Runtime audit found that broad coverage alone did not directly prove exact
  doctor copy, all-blank degradation, or actual diagram fallback reuse. Direct
  regression tests were added before handoff.
- The first D.2 review round did not rubber-stamp the green suite. It found a
  false-unavailable model decision, a dynamic-fallback cache hole, two missing
  ingest audit fields, a process-only gateway migration failure, and eager
  irrelevant inspectors. All were corrected and re-reviewed.
- Adversarial review then exercised real Google SDK shapes rather than the
  existing string/list fixtures. It reproduced missed truncation for
  `FinishReason.MAX_TOKENS` and hidden network calls from Pager auto-pagination.
  Both blockers were fixed; the same real-SDK probes then passed.

## Validation outcome communicated

The corrected implementation is green across Python 3.10, 3.13, and 3.14 with
2,358 passing tests and 5 skips in each environment. The plain-wheel PPTX smoke
also passes, and the final aggregate gate reports 20/20 passing checks. The
permitted next action is a draft PR for user review.
No merge, tag, release publication, or direct issue closure is authorized in
this task.
