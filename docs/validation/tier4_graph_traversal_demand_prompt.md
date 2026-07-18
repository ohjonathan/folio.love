---
id: tier4_graph_traversal_demand_prompt
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: claude
depends_on: [graphify_lessons_for_folio]
---

# Tier 4 Graph-Traversal Demand-Validation — Prompt

This artifact is the task specification that drove the run, preserved verbatim in
substance per the Validation Run Documentation Standard (`AGENTS.md`).

## Objective

Create the **pre-P0 demand-validation package** recommended by merged PR #89
(`docs/reports/graphify_lessons_for_folio.md`). Determine whether recurring, real
engagement work justifies implementing a narrowly defined document-graph
projection.

This is a **documentation and evidence-gathering task only**. Do **not** implement
graph runtime code, commands, schemas, caches, proposal overlays, or entity
traversal.

## Required activation (before planning or editing)

1. Read and follow `AGENTS.md`.
2. Run `ontos activate`.
3. Read the Tier 1 section of `Ontos_Context_Map.md`.
4. Because `.llm-dev/config.yaml` exists, run `scripts/llm-dev doctor`.
5. Load the task-critical documents:
   - `docs/reports/graphify_lessons_for_folio.md`
   - `docs/product/02_Product_Requirements_Document.md`
   - `docs/product/06_Prioritization_Matrix.md`
   - `docs/architecture/Folio_Ontology_Architecture.md`
   - `docs/specs/tier4_discovery_proposal_layer_spec.md`
6. Inspect the current graph, search, synthesis, digest, and proposal
   implementations only as needed to verify existing behavior.
7. Confirm the loaded Ontos document IDs before proceeding.

## Workspace safety

- Inspect the current branch and working-tree status.
- Preserve all existing user changes and untracked files.
- If the checkout is dirty or belongs to another feature, use an isolated
  worktree based on the latest `origin/main`.
- Do not modify unrelated files.
- Do not expose or commit client-confidential content, credentials, or API keys.

## Evidence boundary

Use only a sanitized or explicitly approved retained corpus. Do not invent "real
engagement" evidence. If no approved corpus is available:

1. Produce the complete scenario template and evidence inventory.
2. Explain exactly what approved material is missing.
3. Mark the demand gate `NOT EVALUATED`.
4. Stop before making any implementation recommendation.
5. Do not substitute synthetic success claims.

Repository fixtures may be used to test the validation *method*, but they must be
clearly labeled as fixtures and cannot independently satisfy the real-demand gate.

## Scenario package

Create 10–15 representative scenarios covering: document explanation; directed
path discovery; change-impact / affected-document analysis; active-engagement
scoping; flagged-document handling; ambiguous seed resolution; high-fan-out digest
or hub behavior; cycles or invalid `supersedes` relationships; cross-engagement
exclusion.

Composition target (at least): 3 `explain`, 3 directed `path`, 4 `affected`, and
2–5 cross-cutting trust / scope / ambiguity / hub / cycle scenarios.

For every scenario record: stable scenario ID; operator question and consulting
job; why it is decision-relevant; approved corpus and engagement; exact seed
document IDs or titles; expected seed-resolution behavior; allowed relation types;
expected directed path or affected set; canonical source and provenance
expectations; flagged-document exclusions; cross-engagement exclusions; expected
truncation or hub disclosures; current workflow (Obsidian, CLI, or text search);
observed friction or failure mode; deterministic acceptance oracle; and whether the
scenario supports or weakens the case for P0.

Use exact expected sets and paths wherever possible. Do not rely on an LLM judge
for deterministic traversal correctness.

## Validation thresholds (from PR #89)

1. **Scope and identity: 100%** — exact ID resolution, ambiguity refusal,
   active-engagement defaults, zero unrequested flagged or cross-engagement leakage.
2. **Traversal correctness: ≥ 90%** — directed paths and affected sets match the
   gold expectations; no incorrect causal direction is presented.
3. **Explanation completeness: 100%** — every emitted node and edge has canonical
   source, direction, edge class, trust posture, and exclusion/truncation
   disclosures.

Record operator timing only as qualitative supporting evidence; do not make speed
the primary gate.

## Decision rules

The final decision must be one of:

- `GO`: recurring real questions justify the narrowly defined P0.
- `NO-GO`: the current workflow is adequate or canonical relation coverage is
  insufficient.
- `NOT EVALUATED`: an approved representative corpus or required evidence was
  unavailable.

A `GO` decision authorizes only a future **specification** for: a shared
active-engagement resolver; a clean, in-memory, document-only directed projection;
`folio graph explain`; directed `folio graph path`; and bounded, relation-aware
`folio graph affected`. It does not authorize implementation during this task.

Explicitly out of scope: `folio graph query`; semantic or full-corpus retrieval
changes; proposal overlays; structured-evidence schema migration; entity nodes or
FR-805 completion claims; persistent graph files; incremental caching; graph
databases; MCP or agent integrations; communities or centrality.

## Required artifacts (Tier 4 validation run, under `docs/validation/`)

1. `tier4_graph_traversal_demand_report.md`
2. `tier4_graph_traversal_demand_session_log.md`
3. `tier4_graph_traversal_demand_chat_log.md`
4. `tier4_graph_traversal_demand_prompt.md` (this file)

If the raw interaction transcript cannot be exported, the chat-log artifact must
state that the raw transcript remains in the Claude Code session, explain why it
cannot be exported, provide an accurate decision-and-rationale summary, and
preserve dead ends, missing evidence, and unresolved questions.

The report must include: executive decision; corpus and confidentiality boundary;
scenario inventory; scenario-by-scenario results; aggregate threshold results;
canonical relation-coverage observations; limitations and missing evidence; the
`GO` / `NO-GO` / `NOT EVALUATED` verdict; the exact next step; and confirmation that
no runtime implementation was performed. The session log must include exact
commands, exit codes, errors, corrective actions, and testing results.

## Validation (before publishing)

Verify all local Markdown links and anchors; run `ontos map --sync-agents`; run
`ontos doctor`; run `git diff --check`; run any documentation/framework
verification required by `AGENTS.md`; confirm no runtime code, schemas, or tests
changed; inspect the final diff for confidential or machine-local paths. Do not
create Tier validation claims the evidence does not support.

## Delivery

Run the Ontos session-end workflow; commit only the intended documentation
artifacts and generated Ontos metadata; push the isolated branch; open a **draft**
pull request targeting `main` stating the demand-gate result, whether approved
real-engagement evidence was available, that no runtime implementation occurred,
the validation commands and results, and any blockers or follow-up decisions. Do
not create, close, or modify GitHub issues unless separately authorized.
