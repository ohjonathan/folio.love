---
id: tier4_real_corpus_graph_traversal_prompt
title: "Tier 4 Real-Corpus Graph-Traversal Demand Validation — Prompt"
type: validation_prompt
status: complete
created: 2026-07-17
review_status: clean
---

# Prompt — Tier 4 Real-Corpus Graph-Traversal Demand Validation

> The controlling prompt is reproduced below **verbatim**, except the literal
> corpus path is redacted to `$CORPUS_ROOT` per the privacy rule ("Never place
> the literal corpus path in committed artifacts"). This prompt authorizes local
> inspection but is **not** a signed retention/publication authorization.

---

You are running a privacy-sensitive, pre-P0 graph-traversal demand-validation against a real local corpus.

**Working directories**

Corpus: `$CORPUS_ROOT`

The corpus directory is the starting directory. Locate the local `folio.love` repository separately and use merged PRs #89 and #90 as the governing specifications.

Set local aliases:

```
export CORPUS_ROOT="$CORPUS_ROOT"
export FOLIO_ROOT="<discovered-local-folio.love-path>"
```

Never place the literal corpus path in committed artifacts. Use `$CORPUS_ROOT`.

**Authorization boundary**

The operator authorizes: local, read-only inspection of this corpus; local computation of sanitized aggregate statistics; local preparation of validation artifacts.

The operator has not authorized: modifying the corpus; committing corpus files, excerpts, titles, identifiers, names, or mappings; uploading corpus content to GitHub, web services, MCP servers, other models, or external tools; pushing a branch or opening a pull request; treating this instruction as a signed retention or publication authorization.

Do not use subagents or external model calls with corpus content. Do not run commands that modify, normalize, rename, or rewrite corpus files.

**Objective**

Determine whether this real corpus can satisfy the evidence requirements in merged PR #90 and support a real-demand verdict for the graph-traversal proposal.

This is demand validation, not implementation. Do not implement: a graph projection or runtime; graph CLI commands; schemas or caches; entity traversal; proposal overlays; graph databases or MCP integrations.

The possible demand verdicts are `GO`, `NO-GO`, or `NOT EVALUATED`. Apply the evidence rules from PRs #89 and #90 exactly. Do not manufacture missing evidence.

The future implementation thresholds—scope/identity 100%, traversal correctness ≥90%, and explanation completeness 100%—remain `NOT EVALUATED` because no product traversal implementation exists. Do not confuse corpus/oracle feasibility with implementation correctness.

**Step 1: Activate governing repositories** — Read `AGENTS.md`; run Ontos activation + read Tier 1 context map; run `scripts/llm-dev doctor` if `.llm-dev/config.yaml` exists (record failures honestly); read `docs/reports/graphify_lessons_for_folio.md`, `docs/validation/tier4_graph_traversal_demand_report.md` + its prompt/session log/chat log, `tests/validation/tier4_graph_traversal_demand_oracles.py`, and the relevant ontology/PRD sections; if the corpus has its own governing instructions, read and follow them. Report `Loaded: [document IDs]`. Do not update `folio.love/main`.

**Step 2: Qualify the corpus safely** — Read-only structural inventory (prefer filenames/frontmatter/relation metadata/aggregate counts over bodies): document count and types; engagement boundaries; frontmatter parseability/schema consistency; unique/duplicate ids; missing/duplicate titles; counts for `depends_on`, `draws_from`, `impacts`, `relates_to`, `supersedes`, deferred `instantiates`; unresolved and cross-engagement targets; `review_status`/flagged/extraction-confidence distributions; digest outputs + aggregation edges; `supersedes` chains and cycles; high-fan-out nodes + candidate hub threshold; writer provenance (human / digest-aggregation / proposal-flow promotion / legacy-unattributed); naturally ambiguous titles; more than one client/engagement. Replace real nodes with aliases; keep any alias map temporary and local; delete before completion; never quote bodies.

**Step 3: Check all seven evidence requirements** — (1) approved sanitized/retained vault; (2) 10–15 real recurring operator questions (who asked, recurrence); (3) real directed-relation coverage/topology; (4) real trust-state + digest distributions; (5) natural ambiguity + versioning; (6) baseline friction; (7) authorization record (use/retention/cross-engagement). Topology alone cannot prove recurring demand; do not invent questions; inferred candidates are separate and cannot satisfy the gate; this prompt is not a signed retention/publication record; missing required evidence → `NOT EVALUATED`; `NO-GO` only if workflows are shown adequate / relations insufficient / questions do not recur; `GO` only if real attributable recurring, materially-awkward questions exist.

**Step 4: Retarget the scenario package locally** — If the corpus qualifies, retarget PR #90's 14-scenario structure (4 explain / 3 directed path / 4 affected / 3 cross-cutting, ≥2 weakeners) covering exact/ambiguous resolution, directionality, cross-engagement refusal, flagged-seed/transit, digest exclusion, hub suppression, representative + alternate-path counts, relation-aware affected, version lineage, cycle safety. Use only aliases in artifacts. Compute gold sets/paths with a deterministic, stdlib-only validation script that: reads without modifying; enforces endpoint + transit scope; distinguishes out-of-scope refusal from disconnection; includes a negative control; preserves direction; exposes excluded-node counts; deterministic ordering; fails non-zero on invariant violations. Preserve a sanitized aggregate receipt; do not preserve raw paths with real ids. If fewer than 14 defensible scenarios exist, do not pad — report the shortfall and its verdict effect.

**Step 5: Measure current-workflow friction** — For every real attributable operator question, evaluate current workflow via Obsidian/backlinks, Dataview, `folio graph status`/`graph doctor`, local text search. Record steps, elapsed time, ambiguity, incorrect-direction risk, scope-leakage risk, whether already answered. No historical error-rate claims unless records exist; a one-time benchmark is supporting, not recurrence.

**Step 6: Prepare the required artifacts locally** — Under `folio.love/docs/validation/`: `tier4_real_corpus_graph_traversal_{report,session_log,chat_log,prompt}.md`, following the repository's validation-run documentation standard. The report must include corpus qualification; privacy/authorization boundary; sanitized aggregate profile; evidence checklist (pass/fail/not-available); real vs inferred questions; scenario coverage + sanitized oracles; baseline friction; limitations; explicit verdict; implementation thresholds separately `NOT EVALUATED`; exact next authorization. The session log preserves exact commands + exit codes with the corpus path redacted to `$CORPUS_ROOT`. For the chat log, use the platform exception if raw export is unavailable. Copy this complete prompt into the prompt artifact.

**Step 7: Privacy and quality gates** — Before staging verify: no client/individual names; no PII; no real titles; no real canonical ids; no excerpts; no absolute home or cloud-storage paths; no corpus files or alias mappings; no credentials/tokens; no raw sensitive output; all claims trace to sanitized aggregates; Markdown links/anchors resolve; deterministic script output matches the saved receipt; `git diff --check` passes; existing tests pass in proportion to the documentation-only change. Delete temporary id mappings and sensitive scratch; confirm deletion in the session log without revealing contents.

**Stop boundary** — Do not push, open a PR, create an issue, or publish. Stop after presenting: (1) corpus suitability; (2) evidence-checklist result; (3) proposed demand verdict; (4) sensitive-data/redaction audit result; (5) local artifact paths and branch/worktree; (6) commands and tests run; (7) remaining blockers; (8) whether artifacts are safe to review locally before publication. If evidence supports a `GO`, the next authorized work is still only a specification for the active-engagement resolver, in-memory document projection, `graph explain`, directed `graph path`, and bounded `graph affected`. Do not implement them.
