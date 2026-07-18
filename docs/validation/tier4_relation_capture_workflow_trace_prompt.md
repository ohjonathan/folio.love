---
id: tier4_relation_capture_workflow_trace_prompt
title: "Tier 4 Relation-Capture Workflow Trace — Controlling Prompt (Issue #92 WP A)"
type: validation_prompt
status: complete
created: 2026-07-18
review_status: clean
---

# Prompt — Tier 4 Relation-Capture Workflow Trace (Issue #92 Work Package A)

> The controlling prompt is reproduced below **verbatim**. It authorizes
> repository inspection, read-only research agents, documentation artifacts, a
> new branch and commit, pushing the branch, opening a draft PR, and commenting
> on Issue #92. It does **not** authorize product/runtime implementation, schema
> changes, new CLI behavior, relation backfilling, corpus-body reading, or
> closing Issue #92.

---

You are the implementation orchestrator for:
- Repository: `ohjonathan/folio.love`
- Issue: https://github.com/ohjonathan/folio.love/issues/92
- Work package: **A — Repository workflow trace**
- Governing evidence: merged PRs #89, #90, and #91

Although this is an implementation-orchestrator run, the authorized deliverable is discovery evidence only. Do not implement relation capture or graph traversal.

## Objective
Determine precisely why six real Folio vaults contain zero usable `depends_on` and `draws_from` relationships.
Trace the complete lifecycle of canonical relations:
```text
schema → authoring surface → writer → persistence → validation
       → proposal/promotion → reader → operator-facing use
```
Produce a defensible root-cause classification and identify the evidence required for Issue #92 Work Packages B and C.

## Authorization
The operator authorizes:
- repository inspection;
- parallel read-only research agents;
- documentation artifacts;
- a new branch and commit;
- pushing the branch;
- opening a draft PR;
- commenting on Issue #92 with the result.
The operator does not authorize:
- product or runtime implementation;
- schema changes;
- new CLI behavior;
- artificial relation backfilling;
- edits to real corpora;
- reading confidential corpus bodies;
- publishing client information;
- closing Issue #92;
- declaring `AUTHORIZE RELATION-CAPTURE SPEC` before Work Packages B and C.

## Phase 1: establish a clean workspace
1. Locate the local `folio.love` repository.
2. Inspect `git status`, branch, remotes, and recent history.
3. Preserve all existing work.
4. Fetch current `origin/main`.
5. Create a clean branch from current `origin/main`:
   ```text
   docs/issue-92-relation-workflow-trace
   ```
6. If the existing checkout is dirty, create a separate worktree. Do not reset, restore, clean, or overwrite user changes.
7. Confirm merged PRs #89, #90, and #91 are present.

## Phase 2: activate repository governance
1. Read `AGENTS.md` completely.
2. Run the required Ontos activation.
3. Read the Tier 1 context map.
4. Load the relevant product, ontology, architecture, validation, proposal-flow, digest, graph, and template documents.
5. If `.llm-dev/config.yaml` exists, run:
   ```bash
   scripts/llm-dev doctor
   ```
6. If the framework checkout remains unavailable, record the failure honestly and continue with the documentation-only discovery. Do not initialize or download the framework unless already authorized by repository policy.
7. Fetch and read Issue #92.
Report:
```text
Loaded: [document IDs]
```

## Phase 3: orchestrate parallel repository research
Use up to four read-only research agents if Claude Code supports them. The main orchestrator owns final interpretation and all file writes.
Do not let research agents modify files.

### Agent A — schema and ontology contract
Trace:
- canonical definitions of:
  - `depends_on`
  - `draws_from`
  - `impacts`
  - `relates_to`
  - `supersedes`
  - deferred `instantiates`;
- allowed document types;
- field shapes and cardinality;
- direction semantics;
- validation rules;
- frontmatter models;
- serialization and parsing;
- migration or compatibility behavior.
Deliver evidence with repository-relative file paths and line numbers.

### Agent B — readers and operator-facing use
Trace every consumer of canonical relations, including:
- graph status and doctor;
- search;
- synthesize;
- document loading;
- validation;
- reporting;
- proposal inspection;
- CLI human output;
- JSON output;
- tests and fixtures.
For each reader, state:
- which relation fields it consumes;
- whether it follows direction;
- whether it is library-wide or engagement-scoped;
- whether it exposes relations to operators;
- whether it merely validates or actually answers a workflow question.

### Agent C — writers and authoring surfaces
Trace every path that could persist relation fields:
- scaffolding;
- templates;
- document creation;
- capture/import;
- interview or interaction ingestion;
- extraction;
- digest creation;
- proposal generation;
- proposal approval or promotion;
- migration;
- direct CLI editing;
- automatic writers;
- human-authored frontmatter.
For every candidate writer, determine:
- whether it writes `depends_on` or `draws_from`;
- whether it writes another relation instead;
- whether it emits a proposal without promoting it;
- whether it is reachable through a documented operator workflow;
- whether tests prove persistence to canonical frontmatter.

### Agent D — documentation, tests, and adoption contrast
Trace:
- user documentation;
- command help;
- templates and examples;
- onboarding or kickoff guidance;
- tests exercising relation creation;
- synthetic fixtures versus real-workflow fixtures;
- proposal promotion documentation;
- any telemetry or retained usage evidence.
Use `impacts`, `supersedes`, or another populated relation as a control where helpful:
- Why can that relation appear in real data?
- Which writer or workflow produces it?
- What equivalent path is absent for `depends_on` and `draws_from`?

### Research-agent rules
Each agent must:
- use `rg` or similarly precise repository searches;
- inspect matched implementations rather than reporting occurrence counts alone;
- distinguish current behavior from plans and deprecated behavior;
- cite path and line evidence;
- record negative-search scope and commands;
- avoid claims based solely on filenames;
- return confidence and unresolved questions.

## Phase 4: independently reconcile the traces
The main orchestrator must independently inspect all decisive files.
Do not accept an agent conclusion without checking its evidence.
Construct a relation-lifecycle matrix with these columns:
| Relation | Schema owner | Parser | Canonical writer | Human authoring surface | Automatic writer | Proposal source | Promotion path | Validator | Runtime readers | Operator-facing workflow | Tests | Documentation | Real-use evidence | Gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
At minimum, complete the matrix for:
- `depends_on`
- `draws_from`
- `impacts`
- `relates_to`
- `supersedes`
- `instantiates`
Every populated cell must cite evidence. Use `None found in searched scope` where appropriate and record the search scope.

## Phase 5: trace the two target fields end to end
For both `depends_on` and `draws_from`, answer:
1. Where are they defined?
2. Which document types may carry them?
3. How are they parsed?
4. How are they validated?
5. Which code paths read them?
6. Which code paths write them?
7. Can an operator create them without manually editing YAML?
8. Can an automated workflow create them?
9. Can a proposal contain them?
10. Can a proposal be promoted into canonical frontmatter?
11. Do templates prompt operators to add them?
12. Does command help explain them?
13. Do tests prove a complete write/read lifecycle?
14. Are missing relations rejected, ignored, or treated as optional?
15. Is there any engagement-scoped workflow that depends on them?
16. Is the relation system implemented as a validator without an adoption path?
Also trace one populated control relation to show why it appears where the dependency relations do not.

## Phase 6: classify the root cause
Classify each target field using one or more of these labels:
- `WRITER ABSENT`
- `WRITER PRESENT BUT UNREACHABLE`
- `WRITER PRESENT BUT UNDOCUMENTED`
- `MANUAL-YAML-ONLY`
- `TEMPLATE GAP`
- `PROPOSAL-PROMOTION GAP`
- `SCHEMA OR VALIDATION BLOCKER`
- `READER WITHOUT AUTHORING PATH`
- `WORKFLOW ADOPTION GAP`
- `REAL-DEMAND UNKNOWN`
- `INCONCLUSIVE`
For every classification provide:
- evidence;
- counterevidence;
- confidence: high, medium, or low;
- what would falsify it.
Do not classify absence in six vaults as proof of absent demand.

## Phase 7: identify the smallest next experiment
Work Package A may identify a hypothesis, but it cannot authorize a specification.
Define the smallest evidence-producing next experiment for Work Packages B and C:
- which 10–15 operator questions must be collected;
- which operator roles or workflows should supply them;
- what current-workflow observations are required;
- what repository finding those observations will test;
- what result would support a relation-capture specification;
- what result would support `NO-GO`;
- what missing evidence would preserve `NOT EVALUATED`.
Do not design the feature beyond what is necessary to frame the experiment.

## Phase 8: produce the required artifacts
Treat this as a Tier 4 discovery/validation run and follow the repository’s four-artifact standard.
Create:
1. `docs/validation/tier4_relation_capture_workflow_trace_report.md`
2. `docs/validation/tier4_relation_capture_workflow_trace_session_log.md`
3. `docs/validation/tier4_relation_capture_workflow_trace_chat_log.md`
4. `docs/validation/tier4_relation_capture_workflow_trace_prompt.md`
Copy this complete prompt into the prompt artifact.

### Report requirements
The report must include:
- executive answer;
- scope and governing evidence;
- methodology and searched surfaces;
- relation-lifecycle matrix;
- detailed `depends_on` trace;
- detailed `draws_from` trace;
- populated-relation control comparison;
- root-cause classifications;
- evidence and counterevidence;
- repository gaps;
- implications for Issue #92;
- Work Package B/C evidence plan;
- explicit decision boundary;
- limitations and unresolved questions.
Use repository-relative file links and line references. Do not include machine-local paths.

### Session-log requirements
Record chronologically:
- exact commands;
- exit codes;
- agent dispatches;
- agent outputs or sanitized summaries;
- contradictions found;
- corrections made;
- validation results;
- GitHub publishing actions.

### Chat-log requirements
Preserve the raw transcript when export is possible. Otherwise use the platform exception and provide a decision-and-rationale summary stating where the original transcript remains.

## Phase 9: validate the report
Run:
- source-link and line-reference verification;
- Markdown link and anchor verification;
- `ontos map --sync-agents`;
- `ontos doctor`;
- `git diff --check`;
- targeted relation/schema/graph/proposal tests identified during the trace;
- the full test suite if the repository instructions or changed files require it;
- a secret and machine-path scan.
Verify:
- no `/Users/` paths;
- no credentials;
- no client or engagement data;
- no corpus excerpts;
- no unsupported statement that a writer is absent;
- no claim that real demand exists or does not exist;
- no implementation changes.
The only intended changes should be documentation and Ontos-generated metadata.

## Phase 10: update Issue #92’s status without closing it
The report must end with one Work Package A result:
- `AUTHORING PATH ABSENT`
- `AUTHORING PATH EXISTS BUT IS NOT ADOPTED`
- `AUTHORING PATH PARTIAL OR BROKEN`
- `INCONCLUSIVE`
This is a Work Package A result, not Issue #92’s final exit criterion.
Issue #92 must remain open for Work Packages B and C.

## Phase 11: commit, push, and open a draft PR
After all validation passes:
1. Review the full diff.
2. Stage only intended artifacts and generated metadata.
3. Commit with:
   ```text
   docs: trace canonical relation creation workflow
   ```
4. Push without force.
5. Open a draft PR against `main`.
Suggested PR title:
```text
docs: trace missing canonical relation-authoring path
```
The PR body must include:
- Issue #92 linkage;
- Work Package A result;
- primary root cause;
- relation-lifecycle summary;
- tests and validation;
- explicit no-implementation boundary;
- next evidence required from Work Packages B and C.

## Phase 12: update Issue #92
Add one concise issue comment containing:
- draft PR URL;
- Work Package A result;
- three strongest findings;
- remaining uncertainty;
- exact Work Package B/C next step.
Do not close Issue #92 or change its exit criterion.

## Stop conditions
Stop and report a blocker if:
- current `main` does not include PR #91;
- repository instructions cannot be loaded;
- evidence is insufficient to support a root-cause classification;
- sensitive material would need to be published;
- unrelated changes cannot be isolated;
- validation fails and cannot be corrected within documentation scope.
Do not implement a workaround.

## Final response
Return:
1. Work Package A result;
2. root-cause classifications for `depends_on` and `draws_from`;
3. strongest evidence;
4. control-relation comparison;
5. unresolved questions;
6. Work Package B/C experiment;
7. artifact paths;
8. tests and validation;
9. commit SHA;
10. branch;
11. draft PR URL;
12. Issue #92 comment URL;
13. confirmation that no product implementation occurred.
The run is complete only when the repository trace is auditable, the draft PR exists, and Issue #92 is updated for the next evidence-producing work.
