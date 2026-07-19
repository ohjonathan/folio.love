---
id: folio-relation-capture-operations-B.1-claude-sonnet-ux-product
deliverable_id: folio-relation-capture-operations
phase: B.1
role: product
family: claude-sonnet-ux
assigned_family: claude-sonnet-ux
actual_family: claude-sonnet
provider_limited_fallback: false
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection]
---

# Product review — folio-relation-capture-operations / B.1 / product

**Scope note:** Phase C (implementation) has not started — `folio/capture.py`,
`folio/envelope.py`, `folio/managed_docs.py`, `folio/deliverable_docs.py`,
`folio/link_authoring.py` do not exist yet, and `git diff main --stat` on this
branch shows no code changes, only the new spec/tracker/manifest/validation
docs. This is a design-level review of the frozen spec
(`docs/specs/folio_relation_capture_operations_spec.md`) and plan
(`you-are-the-primary-ancient-breeze.md`) against the existing `folio/cli.py`
conventions and `README.md`. All findings are static-inspection of the design
contract, not of running code.

## Findings

**[CONCERN] Title-resolving read commands vs. exact-ID-only write commands create a guaranteed first-use trap**
`folio/graph_queries.py:_resolve_seed` (used by `graph explain`/`path`/`affected`) already accepts either an exact registry ID *or* a document title (falls back to `projection.title_index`, with `ambiguous_title` disambiguation). The new spec §5 (frozen) requires `links add`/`links remove` to accept "exact registered source IDs and literal target IDs only... No fuzzy title resolution is used for writes." The documented normal workflow chains these two command families back-to-back (`analysis init/deliverable init → links add|remove → graph explain/path/affected`), and `graph path SOURCE TARGET` / `links add SOURCE_ID TARGET_ID` use the identical two-positional-argument shape. An operator who just ran `folio graph explain "Q3 Market Sizing"` successfully will reasonably retype the same title into `folio links add "Q3 Market Sizing" ... `and get a bare `source_not_found` — a plausible, deliberate design choice (safety: no fuzzy mutation) delivered through a confusing error, because nothing in the frozen contract requires the message or help text to explain *why* the same string that worked for `graph explain` doesn't work here.
Suggested wording: freeze the `source_not_found` / `target_not_found` message to read `Source document 'X' not found in registry. links add/remove require the exact registered ID (titles are not resolved here) — run 'folio status' or 'folio graph explain "X"' to look up the ID.` Also add one sentence to the `links add`/`links remove` `--help` docstrings: `SOURCE_ID and TARGET_ID must be exact registered document IDs, not titles — unlike 'folio graph explain', title lookup is not supported for writes.`

**[CONCERN] `deliverable init` ships every deliverable pre-flagged, so the documented next workflow step fails on the very first try**
Spec §11 makes `review_status: flagged` / `review_flags: ["deliverable_requires_review"]` unconditional for every `deliverable init` (all four subtypes, no opt-out). The plan's own headline workflow is `deliverable init → links add`. Per spec §6.1 gate 10, `links add` refuses with `flagged_input_requires_opt_in` whenever either endpoint is flagged, unless `--include-flagged` is passed. That means: **the second command in the documented onboarding flow will refuse by design, 100% of the time, for every deliverable**, until the operator either passes `--include-flagged` or hand-edits YAML frontmatter to clear `review_status` (there is no CLI verb to clear it — confirmed by the existing `promote` command at `folio/cli.py:3097` telling operators to hand-edit frontmatter, the only existing precedent). This is foreseeable and the spec is silent on softening it.
Suggested wording: (1) have `deliverable init`'s human-mode success output proactively print `Note: created with review_status: flagged (deliverable_requires_review). 'folio links add' involving this document will require --include-flagged until it is reviewed.`; (2) state the same interaction explicitly in the README workflow narrative the plan commits to adding, so the "normal workflow" isn't documented as if it runs cleanly end-to-end.

**[CONCERN] Human-mode wording for a no-op (`changed:false`) is unspecified — risk of an indistinguishable "success" line for a real mutation and a no-op**
Spec §6.1.8 and §6.2.5 nail down the JSON contract (`changed:false`, no receipt, no lock) for idempotent add/remove, but neither the spec nor the plan specifies the *human-mode* text for that case. The existing codebase convention for adjacent commands prints an identical-shaped success line regardless of whether anything changed (e.g. `provenance stale remove-doc` prints `✓ Removed {count} stale link(s)` for both `count=0` and `count>0`). If `links add`/`links remove` follow that same unexamined pattern, an operator re-running a command (e.g. after a flaky terminal, or to double check) would see `✓ Added depends_on: A -> B` whether or not a new edge was actually written, undermining exactly the "is a no-op clearly communicated" requirement this review is asked to check.
Suggested wording: freeze two distinct human-mode lines — new edge: `✓ Added depends_on: A -> B (origin: operator_authored)`; no-op: `= No change: depends_on A -> B already present (origin unchanged)`. Same distinction for remove: `✓ Removed …` vs `= No change: … not present`.

**[CONCERN] Error-message wording for the opt-in gates is not frozen, so the spec cannot yet be confirmed to satisfy its own actionability bar**
Spec §10.3 freezes the error *codes* (`cross_engagement_requires_opt_in`, `flagged_input_requires_opt_in`, `target_unscoped`, `cross_client_forbidden`, etc.) but not their human-readable message text. The existing codebase already has a strong, good precedent to imitate almost verbatim — e.g. `folio/cli.py:2536` (`"...use --include-flagged to act on them."`) and `folio/cli.py:2481` (`"...use --include-flagged to review)"`). Because this precedent exists and is good, the gap is fixable trivially, but as currently written an implementer could satisfy the letter of the frozen spec with a message that names the code but never names the flag (e.g. just `"cross_engagement_requires_opt_in"`), which would fail the exact bar this review was asked to enforce.
Suggested wording: add to spec §10.3 a literal message-template table, e.g. `cross_engagement_requires_opt_in`: `"Target '{target_id}' is in a different engagement ({target_engagement}) than source scope ({source_scope}). Pass --cross-engagement to allow this same-client cross-engagement edge."`; `flagged_input_requires_opt_in`: `"{endpoint} is flagged for review (review_status: flagged). Pass --include-flagged to author a relationship involving it."`. Keep `cross_client_forbidden`'s existing no-leak constraint (§6.1.9) untouched — do not add target metadata to that one message.

**[NIT] `links add`/`links remove` sit in the same verb group as proposal review (`confirm`/`reject`/`confirm-doc`/`reject-doc`) with a different ID semantics — help text needs to draw the line explicitly**
`links confirm PROPOSAL_ID` and `links confirm-doc DOC_ID` act on an existing enrich-generated proposal; the new `links add SOURCE_ID TARGET_ID` writes an edge directly with no proposal in the loop at all. The plan (§ CLI grammar) already commits to updating the `links` group help to cover "both direct relationship authoring... and proposal review," which is the right instinct — flagging only to make sure that update spells out the distinction operationally, not just topically, so an operator doesn't expect `links add` to consume/dismiss a pending `links review` entry for the same pair.
Suggested wording for the `links` group docstring: `"add"/"remove" write depends_on/draws_from edges directly and do not touch the proposal queue; "review"/"confirm"/"reject"(-doc) act only on proposals folio enrich already generated for supersedes/impacts/draws_from/depends_on. Use "add" when you know the relationship yourself; use "review"+"confirm" when folio enrich suggested it.`

**[NIT] Identity-only `authorship` object (relationship_id, authoring_source) is JSON-only by the existing rendering pattern; human mode shows only the origin-class string**
Confirmed against current `folio/graph_queries.py`: `_render_explain`/`_render_path`/`_render_affected` only interpolate `v['origin_class']`, `v['trust_posture']`, `v['traversal_eligible']` — the existing `badges` field computed in `_edge_view` (`digest`, `flagged`, `cross_engagement`, `cross_client`, `orphaned`) is already never surfaced in human text today, only in `--json`. The plan's new `"authored"` badge and `authorship` object will, by the same established pattern, be JSON-only too. This is consistent with existing precedent (not a regression this slice introduces) and `origin_class: operator_authored` alone is legible in human mode, so this is a NIT, not a CONCERN: an operator in human mode can tell an edge is operator-authored but not which command authored it without `--json`.
Suggested (optional) wording: if product wants parity, add `authoring_source` to the human line only for `operator_authored` edges: `→ [depends_on] target_id (operator_authored via folio links add, trust=ok, eligible=True)`.

**[NIT] `deliverable init --authority` default is easy to under-read from the grammar block alone**
Spec §3.2/§11: default `authority: captured` (lowest tier), and "a higher authority requires an explicit `--authority`" — correct and safe default, but the CLI grammar synopsis (`[--authority captured|analyzed|aligned|decided]`) does not itself convey that captured is the floor or that skipping the flag is the common case. Low friction risk since captured-by-default is the safe direction, but worth a one-line `--authority` help string.
Suggested wording: `--authority TEXT   Deliverable authority tier (default: captured, the lowest tier — pass a higher tier explicitly, e.g. --authority aligned, once the deliverable has been reviewed).`

**[NIT] `--reason` requires no scripting escape hatch**
`--reason` must be non-empty after `strip()` (good — prevents silent empty-string rationale via Click exit 2, not a domain error, matching existing Click-error conventions elsewhere in the CLI). No `--reason-file`/stdin alternative is offered for long or templated rationale in scripted/batch authoring, but the spec's acceptance criteria don't call for batch authoring, so this is speculative, not a defect.

## Positive observations (no action needed)
- `ScopeOrCommandGroup.parse_args` (`folio/cli.py:35`) already has the v1.3 "once a registered subcommand token is encountered, pass remaining args verbatim" fix, so registering `add`/`remove` as `links` subcommands with positional `SOURCE_ID TARGET_ID` will not collide with the group's bare-scope-argument rewriting. No new grammar-parsing risk here.
- Flag naming is consistent with existing conventions: `--include-flagged` and `--cross-engagement` reuse the exact flag names already established by `graph path`/`graph affected`/`links review`, so an operator who already knows the read-side opt-ins gets them for free on the write side.
- The `SOURCE --RELATION--> TARGET` direction convention matches the existing `graph path SOURCE TARGET` argument order, and `origin_class` is already rendered inline in human `graph explain/path/affected` output today, so the new `operator_authored` value will be visible in human mode "for free" via existing code paths, without bespoke work.
- The "DRAFT — not reviewed/approved/complete" scaffold banner (§11) is an honest, low-risk default that matches Folio's existing posture of marking uncertain/incomplete output (`analysis_unavailable`, `synthesis_requires_review` flags already exist elsewhere in the codebase).
- Cross-client refusal's no-metadata-leak requirement (§6.1.9) is explicit and testable, and is evaluated before the flagged gate reads any frontmatter (§6.1.10) — a genuinely careful ordering choice that protects against an information-disclosure-by-error-message class of bug.

## Disposition

APPROVE-WITH-FIXES
