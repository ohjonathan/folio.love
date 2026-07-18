---
id: tier4_graph_traversal_demand_chat_log
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: claude
depends_on: [tier4_graph_traversal_demand_report]
---

# Tier 4 Graph-Traversal Demand-Validation — Chat-Log Record

**Run date:** 2026-07-17
**Platform:** Claude Code (Opus 4.8), supervised by Jonathan Oh
**Raw transcript location:** the live Claude Code session for this run
**Export status:** **unavailable from this platform**

## Platform exception

Claude Code does not expose a tool that lets the agent export the raw human–AI
conversation transcript to a file. The raw transcript remains preserved inside the
Claude Code session and is the ground truth for this run. In accordance with the
repository's platform exception for validation runs (`AGENTS.md` §"Validation Run
Documentation Standard"), this artifact is a **decision-and-rationale summary**
rather than an invented or edited transcript. It deliberately preserves corrections,
failed approaches, environmental blockers, and unresolved questions rather than
presenting a falsely clean narrative.

## User direction preserved

1. Build the pre-P0 graph-traversal demand-validation package recommended by merged
   PR #89, as a Tier 4 validation run producing the four `docs/validation/` artifacts.
2. Documentation and evidence-gathering **only** — no graph runtime code, commands,
   schemas, caches, proposal overlays, or entity traversal.
3. Use only a sanitized/approved corpus; if none is available, produce the full
   scenario template + evidence inventory, mark the demand gate `NOT EVALUATED`, stop
   before any implementation recommendation, and substitute no synthetic success claim.
4. When asked directly whether an approved corpus was available, the user confirmed:
   *"No approved sanitized or retained real-engagement corpus is currently available…
   The headline verdict must be `NOT EVALUATED`. Do not treat synthetic fixtures as
   satisfying the demand gate, do not recommend `GO` or `NO-GO`, and do not begin
   runtime implementation. Document the approved-corpus absence as the primary blocker."*

## Decisions and rationale

- **Headline verdict `NOT EVALUATED`.** No approved real-engagement corpus exists in the
  repo (confirmed by exploration and by the user). The graphify report itself states
  relation coverage *"has not yet been measured on an approved real engagement, so
  usefulness remains a hypothesis."* Synthetic fixtures cannot satisfy the real-demand
  gate by task rule.
- **Synthetic fixtures used for method rehearsal only.** A 22-document fixture corpus
  (2 engagements + 1 second client + `ref_` template) was authored to exercise every
  required mechanic and to freeze deterministic gold oracles. It is banner-labeled
  SYNTHETIC throughout and is never counted as demand evidence.
- **14 scenarios, 4/3/4/3 composition** (explain/path/affected/cross-cutting), covering
  all nine required categories, with two deliberate **weakener** scenarios (GT-EXP-04,
  GT-AFF-01) so the demand case is not overstated.
- **Deterministic oracles, no LLM judge.** Each scenario's expected set/path/error is an
  exact-match oracle, consistent with the report's position that P0 traversal is
  deterministic.
- **Branch, not worktree.** The checkout was clean and on `main`; the task's worktree
  condition (dirty / another feature) was not triggered, so a plain feature branch off
  `origin/main` was used.

## Wrong turns, corrections, and blockers (preserved)

- **Expectation vs. reality on `folio graph`.** The run initially expected that *no*
  `folio graph` command existed. Inspection corrected this: a `folio graph` group **does**
  exist but is **health-reporting only** (`graph status`, `graph doctor`); there is no
  traversal/projection/`explain`/`path`/`affected` surface. The report states this plainly
  to avoid a false "no graph command" claim.
- **`scripts/llm-dev doctor` FAILED (exit 1).** The `.llm-dev/framework` git submodule is
  uninitialized locally (`git submodule status` → `-94f7a0b…`, empty directory). Decision:
  do **not** initialize it — pulling the external `llm-dev-framework` repo would transmit to
  a third-party repository, which the tenant policy blocks, and the framework's lifecycle
  tooling is not needed for a documentation-only run. Recorded honestly as an environmental
  limitation rather than worked around.
- **Truncated planning-subagent output.** A background design subagent produced a full
  fixture/scenario design, but only the tail of its message was surfaced to the main agent
  via the completion notification. Rather than rely on a partially-visible design, the
  corpus and oracles were re-derived directly from the ontology and then independently
  re-verified. No design content was fabricated from the missing portion.
- **Oracle error caught in round-1 verification (GT-EXP-02).** The first draft claimed the
  flagged daily digest `draws_from` the flagged customer-refs note; it does not, so the
  oracle was corrected to a single incoming edge. **Caveat (do not read this as success):**
  round-1 verification *confirmed the drafted claims* rather than computing them, so it
  anchored on the draft. It reported "13/14 matched", but later maintainer review found P1
  oracle defects it had missed (hub membership, `ref_` scope, and the cross-engagement
  endpoint gate). See [Post-review corrections](#post-review-corrections-round-2); oracles
  are now computed by the deterministic generator.

## Validation outcome communicated

- Demand gate: **`NOT EVALUATED`**. No `GO`/`NO-GO`.
- No runtime implementation performed; only the four validation artifacts + Ontos-generated
  metadata changed.
- The three PR #89 thresholds are themselves `NOT EVALUATED` (no implementation to exercise,
  no approved corpus); the scenarios freeze the gold oracles a future run would be scored on.
- Committed locally on `docs/tier4-graph-traversal-demand-validation` (commit SHA reported to
  the operator). The intended draft PR was **not** opened: `git push` is blocked by the machine-level git-guard
  tenant control (public repo outside the `mckinsey` org, fail-closed) and the operator
  elected **not** to use the sanctioned audited bypass. The branch is left local for a manual
  push decision; no security control was circumvented. No GitHub issue was created, closed, or
  modified.

## Post-review corrections (round 2)

After the repo was made **private**, the operator pushed the branch and draft **PR #90** was
opened. Maintainer review returned **"request changes"** with six findings; all were
addressed (details in the session log Addendum). The important, non-flattering ones:

- **Two P1 oracle errors slipped past round-1 verification.** GT-AFF-02 wrongly removed the
  hub node (`investment-thesis`) from the affected set (hub suppression stops onward
  expansion; it does not delete the hub, which is itself a direct dependent), and GT-AFF-04
  assumed an unscoped `ref_` document resolves inside the active engagement — a scope policy
  PR #89 does not authorize. Root cause: round-1 verification handed the *drafted* claims to
  LLM checkers to **confirm**, so it anchored on the draft rather than computing independently.
- **Fix:** oracles are now **computed** by a deterministic generator
  (`tests/validation/tier4_graph_traversal_demand_oracles.py`) whose verbatim output is
  preserved as an auditable receipt. GT-AFF-02 corrected to `{investment-thesis, valuation,
  final-deck}` (4 uniquely-hidden dependents); GT-AFF-04 reframed as a scope-refusal /
  DEFERRED scenario; GT-PATH-01 alternate count fixed to 2; relation count corrected to five
  v1 relations; publishing receipt appended.
- The `NOT EVALUATED` verdict and the no-runtime-implementation boundary were unaffected and
  remain correct.

## Unresolved questions carried forward

1. Do real operators repeatedly ask these questions, and are they materially awkward on real
   vaults? **Unknown** — the core demand question, unanswerable without an approved corpus.
2. Do real vaults carry enough writer-provenance to classify `proposal-flow` vs.
   `legacy_or_unattributed` edges? **Unmeasured** (fixtures only exercise `human-authored`
   and `digest-aggregation`).
3. What is the empirically-correct hub fan-out threshold and the right depth/result/output
   bounds? **Unknown** — fixture values are illustrative stand-ins.
