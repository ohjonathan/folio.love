---
id: folio-relation-capture-operations-B.2-claude-sonnet-ux-product
deliverable_id: folio-relation-capture-operations
phase: B.2
role: product
family: claude-sonnet-ux
assigned_family: claude-sonnet-ux
actual_family: claude-sonnet
provider_limited_fallback: false
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection]
---

# Product review — folio-relation-capture-operations / B.2 / product

**Scope note:** Phase C has still not started (`git status --short` shows only
the untracked spec/tracker/manifest/validation docs; no `folio/capture.py`,
`envelope.py`, `managed_docs.py`, `deliverable_docs.py`, or `link_authoring.py`
exist). This is a second design-level pass over the revised, still-frozen spec
(`docs/specs/folio_relation_capture_operations_spec.md`), checking whether the
four B.1 product concerns were closed in prose, plus a fresh look at operator
experience. All findings are static-inspection of spec text, not of running
code.

## B.1 closure confirmation

**Title-vs-ID trap — CLOSED.** §10.3 now freezes the message content: `"source_not_found` / `target_not_found` messages state that these commands
accept exact registered ids only (no title matching), to avoid the trap that
`graph explain/path/affected` resolve titles fuzzily while write commands do
not."` This is a contractual requirement on message *content*, not just the
error *code*, and it names the exact failure mode (fuzzy read-resolution vs.
exact-ID writes) my B.1 finding described. The one piece of my suggested fix
not carried forward is the `--help` docstring addition for `links add`/
`links remove` (SOURCE_ID/TARGET_ID are exact IDs, unlike `graph explain`) —
minor, since the error message is the load-bearing fix and fires exactly when
an operator hits the trap; see NIT below.

**Deliverable-flagged → first-links-add friction — CLOSED.** §11's new
"Flagged-workflow note" paragraph states the interaction explicitly: a
freshly created managed document is `review_status: flagged`, so a subsequent
`folio links add` from it requires `--include-flagged`, and "both `init`
commands surface this in their output (human note + `result.review_status`),
and the README workflow narrative states it, so the happy path is not a
surprise." This directly matches my suggested fix's substance (proactive
success-output note + README narrative). See residual gap below on exact note
wording.

**No-op human wording — CLOSED, and tighter than requested.** §10.1 now
freezes literal example text distinguishing the two cases: `changed: true` →
`✓ Added draws_from ...` / `✓ Removed ...`; `changed: false` → `• No change:
edge already present` / `• No change: edge not present`. This is a concrete,
implementable pair of templates (not just a JSON-field requirement), directly
closing the "indistinguishable success line" risk I flagged, and §14.1 adds a
named acceptance criterion ("human-mode no-op wording differs from a real
change") to enforce it in tests.

**Opt-in messages naming flags — CLOSED.** §10.3: `"Fixable-gate messages name
the enabling flag: cross_engagement_requires_opt_in names --cross-engagement;
flagged_input_requires_opt_in names --include-flagged."` This is a testable,
frozen behavioral requirement (not a literal message-template table as I
suggested, but stronger than the gap I flagged — an implementation cannot
satisfy the spec while naming only the error code). §14.1 independently lists
"opt-in error messages name their enabling flag" as a required acceptance
scenario, closing the enforcement gap.

All four B.1 product concerns are substantively resolved in spec prose. Both
B.1 NITs (verb-group help text distinguishing `add`/`remove` from
`confirm`/`reject`; `--authority` default legibility) are not directly
addressed by name in the revision, but neither was load-bearing to this
review's mandate and both remain low-friction implementation details rather
than spec defects.

## New findings

**[CONCERN] The post-init "flagged" note commits to existing, but its exact wording is not frozen the way the no-op wording is, so "clearly told... exactly how to author edges" is not yet guaranteed.**
§11 requires `init` to "surface this in their output (human note +
`result.review_status`)" — but "this" is glossed only as the *fact* that a
subsequent `links add` will require `--include-flagged`, not as literal note
text. Contrast with §10.1 (no-op wording), which freezes concrete example
strings, and with §10.3, which pins a testable rule ("names the enabling
flag") for opt-in-gate *error* messages. The init *success* note has neither:
an implementation could satisfy §11's letter with `Note: created with
review_status: flagged` — true, and arguably "surfacing" the flagged state —
while never mentioning `--include-flagged` or `links add` at all, leaving the
operator to independently discover the opt-in flag only when they hit the
`flagged_input_requires_opt_in` refusal on their very next command. That
refusal message is itself required to name the flag (§10.3), so the operator
is not stranded, but the "no surprise" goal §11 states is weaker in practice
than the "the operator is clearly told" bar this review was asked to check —
the note *can* be reduced to restating a frontmatter field the operator
already sees in `result.review_status`, without ever mentioning the future
command it constrains.
Suggested fix: freeze example note text in §11 the same way §10.1 froze no-op
wording, e.g. `Created <id> (review_status: flagged, deliverable_requires_review). 'folio links add' involving this document will require --include-flagged until it is reviewed.`, and add a corresponding §14.1 acceptance
scenario (parallel to "opt-in error messages name their enabling flag") that
asserts the `init` human-mode note names `--include-flagged` verbatim, not
just the `review_status` field.

**[NIT] Exact-ID `--help` text for `links add`/`links remove` remains unfrozen.**
§10.3 froze the *error-message* content for the title-vs-ID trap (closing the
B.1 CONCERN), but the complementary preventive fix — a one-line addition to
the `links add`/`links remove` `--help` docstrings stating SOURCE_ID/TARGET_ID
are exact registered IDs, not titles, unlike `graph explain` — is still
absent from §3.1 and §11's grammar/behavior text. The error message alone
still requires the operator to fail once before learning the rule; a help-text
line lets a careful operator avoid the trap on the first attempt. Low
severity because the error message is the durable, tested backstop and the
trap is now non-silent.
Suggested fix: add one sentence to §3.1's `folio links add`/`remove` grammar
block: "`SOURCE_ID`/`TARGET_ID` must be exact registered document ids —
titles are not resolved for writes, unlike `graph explain`/`path`/`affected`."

**[NIT] §14.1's "Additional named scenarios required by the B.1 design review" list omits explicit test coverage for two of the four closed product concerns.**
The named-scenario list explicitly enumerates tests for the peer review's
BLOCKER/CONCERNs (cross-client-at-init, registry-corrupt-refusal-vs-rebuild,
removal-receipt scoping, legacy-edge id minting, absolute-path leakage) and
for two of my four concerns (opt-in flag naming, no-op wording), but does not
name a scenario for the `source_not_found`/`target_not_found` exact-ID message
content or for the init flagged-note content. The prose commitments exist
(§10.3, §11) regardless, so this is a test-coverage completeness note rather
than a spec-content gap, and overlaps with (rather than compounds) the CONCERN
above once that note's wording is frozen and testable.
Suggested fix: once the CONCERN above is resolved, add both message-content
checks to §14.1's named-scenario list alongside the existing two.

## Cross-engagement-at-init refusal — confirmed actionable

§11's init scope gate is explicit and directly answers this review's second
check: "Same-client, different-engagement target → `cross_engagement_requires_opt_in`; `init` has no opt-in flag, so the message directs the operator to
create the document and then author that edge with `folio links add
--cross-engagement`." This gives the operator a concrete two-step recovery
(create now, link after with the named flag) rather than a dead-end refusal,
and closes the gap the peer review's BLOCKER identified (init previously had
no scope gate at all). No residual UX issue found here.

## Disposition

APPROVE-WITH-FIXES
