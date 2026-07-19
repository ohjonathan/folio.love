---
id: folio-relation-capture-operations-B.2-gemini-adversarial
deliverable_id: folio-relation-capture-operations
phase: B.2
role: adversarial
family: claude-sonnet
assigned_family: gemini
actual_family: claude-sonnet
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Gemini/Google) blocked by route profile; ran claude-sonnet"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection]
---
> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session; external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Adversarial review — folio-relation-capture-operations / B.2 / adversarial (assigned gemini)

## Method

Pre-implementation design review, round 2. Confirmed against the live tree: `folio/managed_docs.py`,
`folio/link_authoring.py`, `folio/deliverable_docs.py`, `folio/capture.py`, `folio/envelope.py` still
do not exist (`git branch agent/relation-capture-operations` is at the same commit as `main`; the spec,
tracker, manifest, and validation docs are untracked working-tree files). The attack surface is the
revised frozen spec (`docs/specs/folio_relation_capture_operations_spec.md`) checked against my own
B.1 verdict (`...-B.1-gemini-adversarial.md`) and the *real*, current behavior of `folio/links.py`,
`folio/graph_projection.py`, `folio/graph_scope.py`, `folio/tracking/registry.py`, `folio/converter.py`,
and `folio/cli.py`. All findings are static-inspection only — no tests run, no code written.

## B.1 closure verification

**Blocker 1 (init had no cross-client scope gate) — CLOSED for coverage, but inherits a new
correctness gap (see Finding 1 below).** §11 now states plainly that `deliverable init` and hardened
`analysis init` share one `create_managed_document` core that "validates every supplied relation target
ID against the registry **and applies the scope gate** before any write," and the new "Init scope gate
(frozen)" subsection enumerates cross-client → `cross_client_forbidden` (no metadata disclosed),
cross-engagement → `cross_engagement_requires_opt_in` (init has no opt-in flag, so it is an unconditional
refusal at init time), context/reference/same-engagement → allowed, else `target_unscoped`. This is
applied identically to both `deliverable init` and `analysis init` via the shared core, closing the
"deliverable init not covered" half of my B.1 blocker. Disclosure-safety (no target frontmatter read for
a refused cross-client target) is real and correctly inherited from §7. However, the underlying
*correctness* of the classification data source is new attack surface — see Finding 1.

**Blocker 2 (TOCTOU: nothing re-validates the full gate tree under the lock) — NOT FULLY CLOSED.**
§7's new "Re-validation under the lock" paragraph explicitly narrows what gets re-checked after lock
acquisition to exactly two things: "the source `id` integrity and the idempotency check." It does not
say the scope gate (cross-client/cross-engagement) or the flagged gate are re-evaluated under the lock.
The paragraph's closing claim — "the re-check additionally guards against an external edit made between
the initial validation and the locked mutation (best-effort against non-Folio editors)" — frames the
*entire* residual risk as external, non-Folio edits. That framing is not accurate: `folio/converter.py`
(`_recompute_diagram_review_flags` writer, lines ~460–499, invoked from `convert_diagrams`) is a
legitimate, *internal* Folio code path that flips an **existing** document's `review_status` between
`"clean"`/`"flagged"`/`"reviewed"` and writes both the frontmatter (atomic tmp+rename) and
`registry.json` directly — not through `library_lock` as shown in this method. A concurrent
`folio convert`/diagram-retry run against `TARGET` can flip its flagged state in the exact window the
spec's own §6.1 rule 10 gate cares about, and P1's locked re-validation (id + idempotency only) will not
see it. So the residual window is not "external-editor-only, best-effort" as claimed — it includes at
least one concrete, in-repo, non-external Folio write path. Verdict: **partially closed** — id-integrity
and idempotency races are genuinely fixed; the scope/flagged race from the original blocker is not
addressed and the spec's own characterization of the residual risk is inaccurate. See Finding 2 for the
concurrency-independent version of this same gap.

**Blocker 3 (atomicity double-fault: is "manual recovery required" now a distinct, specified outcome?)
— PARTIALLY CLOSED, with one factual error in the accompanying disclosure.** §7 now names two distinct
outcomes ("Rolled back cleanly" vs. "Manual recovery required") with different human/JSON *messages*
(still the same `write_failed` code, which the spec is explicit about — an acceptable alternative to the
B.1-suggested distinct code, since §14.1 requires a test asserting the distinct wording). This closes
the core ask. But the adjoining crash-window disclosure is wrong on the facts: "only the registry
`modified` **cache** may lag until `folio refresh` reconciles it." I read
`folio/tracking/registry.py:reconcile_from_frontmatter` (lines 237–299) directly — its `authoritative`
field list is `["title", "type", "subtype", "client", "engagement", "authority", "curation_level",
"review_status", "review_flags"]`. `modified` is not in it, and never has been (this is the same gap my
B.1 review raised). So `folio refresh` does **not** reconcile a lagging `modified` cache; the divergence
is permanent, not "until refresh reconciles it." The severity is low (a cosmetic staleness in a
non-canonical cache field, not data loss), but a "frozen invariant" section asserting a self-healing
mechanism that does not exist is a correctness defect in the spec text itself, and will mislead an
implementer into skipping a one-line fix (add `modified` to the reconciliation list) that the spec
believes is already in place. Fix: either add `modified` to `reconcile_from_frontmatter`'s authoritative
list, or correct the sentence to say the `modified` cache lag is permanent absent that change.

## New attack findings

**[BLOCKER] "Scope from registry index" (§7, §11) is a single-threaded correctness bug, not just a
race — the same fields are explicitly documented elsewhere in this codebase as registry-stale and
frontmatter-authoritative for exactly this reason.** §7's new "Scope classification (leak-safe,
registry-indexed)" paragraph freezes: "an endpoint's client / engagement / type used for the scope gate
come from the **registry index**... Endpoint `review_status` for the flagged gate is read from the
registry index." Grounding-code check: `folio/graph_projection.py` (`build_projection`, lines 485–497)
carries the comment "Frontmatter-authoritative client/engagement (spec §6.1). If frontmatter reveals the
document is actually cross-client, redact it to a stub even though the registry did not flag it" — i.e.
the existing, shipped v1.7.0 graph code *deliberately distrusts* the registry for exactly `client`/
`engagement` because "the registry can be stale between syncs" (verbatim rationale at line 447–450).
`folio/links.py:_resolve_target_flagged` (lines 90–117) carries the identical rationale for
`review_status`: "`review_status` is frontmatter-authoritative" (line 100), read fresh from the target's
own frontmatter file, never from the registry cache. The new spec picks the *opposite* source for the
identical fields, for the identical write-time question, in the identical codebase, with no `folio
refresh`/reconcile forced as a precondition of `links add`/`links remove`/`init`. Repro (no concurrency
needed): an operator manually re-scopes `TARGET`'s frontmatter (`engagement: E9` → `engagement: E1`, or
`review_status: clean` → `review_status: flagged`, or vice versa) — an explicitly sanctioned workflow
per this very spec's own §11 "Flagged-workflow note" and per `folio promote`'s own error text
(`folio/cli.py:3108-3110`, "set `review_status: reviewed` in the document's YAML frontmatter") — and does
not run `folio refresh` before the next `folio links add SOURCE TARGET --relation depends_on --reason x`
or `folio deliverable init ... --draws-from TARGET`. The gate classifies `TARGET` using whatever
`registry.json` last cached, which can silently disagree with the edit in either direction:
(a) a target that is now genuinely cross-engagement (or cross-client, if a document is ever manually
re-homed) is admitted as same-scope with no opt-in, because the stale registry entry still shows the old,
matching scope — directly violating §12's frozen "Cross-client additions are always refused" and
answering the assignment's "can the init cross-engagement refusal be bypassed?" question: yes, via
ordinary registry staleness, no exploit or race required; (b) a target that was just unflagged
(`review_status: reviewed`) is refused as flagged (`flagged_input_requires_opt_in`) when it should not
be, a correctness/usability regression in the safe direction. §7's "the registry is reloaded" under the
lock (the mechanism meant to close Blocker 2) does not fix this: reloading `registry.json` from disk
re-reads the same possibly-stale cached values — it does not re-derive them from frontmatter the way
`reconcile_from_frontmatter`/`build_projection` do. So "leak-safe" is true in the narrow sense the spec
claims (no cross-client frontmatter is ever read, so no metadata is disclosed in the refusal), but the
*substantive* guarantee — cross-client is always refused, flagged always gated — is not upheld under the
exact staleness condition this same codebase already designed around for these exact fields. Fix: either
(a) classify scope/flagged from the target's frontmatter (mirroring `_resolve_target_flagged` and
`build_projection`'s established precedent) and keep the "never read on refusal path" property by
reading frontmatter *only after* a cheap registry-index pre-filter rules out the impossible-cross-client
case (a two-stage check that only touches frontmatter for candidates the registry-index says are
same-client, closing the disclosure risk without trusting stale data for the final decision), or
(b) explicitly require `links add`/`links remove`/`init` to force a per-target frontmatter-vs-registry
consistency check (a targeted, single-entry `reconcile_from_frontmatter`-style re-derive) for the specific
`client`/`engagement`/`review_status`/`type` fields immediately before the gate runs, and document that
this is what "registry-indexed" now means. Silently trusting a cache this codebase explicitly does not
trust elsewhere for these fields is not an acceptable frozen invariant.

**[CONCERN] The fingerprint's "union of current canonical targets" recompute (§7) is unguarded against a
mixed scalar/legacy + list state across the two canonical fields, which §13 explicitly says can occur.**
§13 (frozen): "Legacy scalar values of a list-valued canonical field are normalized to a list **when
that field is mutated**" — i.e. normalization is scoped to the field actually touched by the current
mutation; the *other* canonical field, if untouched, is explicitly left as-is (§7: "Unrelated frontmatter
keys are preserved semantically"). §7 then requires the fingerprint recompute to fold in "the union of
the document's current `depends_on` + `draws_from` targets." Repro: `SOURCE` has a legacy scalar
`draws_from: T9` (never yet touched by any `links`/`init` command) and, separately, `depends_on: [T1]`.
Operator runs `folio links remove SOURCE T1 --relation depends_on --reason cleanup` — a real, in-scope
mutation. Per §13, only `depends_on` gets normalized to a list as part of *this* mutation; `draws_from`
is untouched and remains the bare scalar string `"T9"`. If the fingerprint-input-gathering step folds
`depends_on + draws_from` with anything resembling `set(fm.get("draws_from", []))` or a `for target in
fm.get("draws_from", [])` loop — the natural, spec-consistent-looking implementation given both fields
are "list-valued canonical fields" everywhere else in the spec — Python will iterate the *string*
`"T9"` character-by-character (`set("T9") == {"T", "9"}`), silently corrupting the fingerprint's input
domain with single-character garbage instead of the real target id, with no exception raised (a string is
iterable, so nothing crashes). This directly threatens the very invariant §7 is trying to protect
("recompute is defensive... cannot crash") — it trades a crash for silent corruption of a frozen,
committed metadata field. The spec never states that the fingerprint-input-gathering step must itself
apply the scalar→list coercion to *both* fields regardless of which one the current command actually
mutated. Fix: add one sentence to §7 requiring the union-gathering step to coerce each of
`depends_on`/`draws_from` independently (scalar → single-element list) *before* forming the union,
regardless of which field the active command is mutating, and add an acceptance-criteria line/test: a
document with one canonical field as a legacy scalar and the other as a list, mutate only the list field,
assert the recomputed `input_fingerprint` input set contains the scalar field's *whole* value, not its
characters.

**[CONCERN] `removed_relationships`' "append-only; ordered by `(removed_at, relationship_id)`" (§8.3) is
internally ambiguous on a `removed_at` collision, and the assignment's own field-validation protocol
(§14.2) is exactly the workload that would trigger one.** "Append-only" (an audit-log property: entries
are never edited or reordered once written) and "ordered by `(removed_at, relationship_id)`" (a sort
invariant) are only simultaneously true if either (a) `removed_at` timestamps are unique per document
(no two removals on the same source ever share a value), or (b) the list is actively re-sorted into
`(removed_at, relationship_id)` order on every append rather than literally appended at the physical tail
in call order. The spec picks neither explicitly. §7/§8 give no sub-second precision guarantee for
`removed_at` (ISO-8601 UTC — commonly rendered at 1-second resolution elsewhere in this codebase, matching
the `modified` date-only convention §7 itself uses two paragraphs earlier). Repro: a single scripted
repair session — precisely the shape of §14.2's disposable-corpus field validation, which explicitly
"exercises... removal + restore" as part of one session against ≥8 edges — issues two or more
`folio links remove` calls against the *same* `SOURCE` document within the same UTC second (trivial under
any reasonably fast machine or a batch script). If the implementation is a literal append (true to the
"append-only" framing, and the natural choice for an audit log that must never reorder history), the two
new receipts land in **call order** (i.e., whichever removal actually executed first under the lock), not
necessarily in ascending `relationship_id` order. A reader or test asserting the frozen "ordered by
`(removed_at, relationship_id)`" invariant will then observe a violation purely as a function of which
`sha256:...` string happened to sort lower — nondeterministic from the operator's point of view (it
depends on the exact `(source_id, relation, target_id, authoring_source)` hash of whichever two edges
happened to collide), and untestable as "the same every run" unless the test fixes the exact edges (hence
the fixed hashes) in advance. Fix: pick one: either (a) state explicitly that `removed_relationships` is
resorted by `(removed_at, relationship_id)` on every write (an active sort, same as the canonical relation
lists' `sorted(...)` treatment in §7) — which then means "append-only" should be reworded to mean
"entries are never removed/edited, only added," not "always physically appended at the list tail" — or
(b) state that ties are broken by true call/lock-acquisition order and `relationship_id` is only a
documentation aid, not an enforced sort key, and drop "ordered by relationship_id" as a testable
claim for the collision case. Either is fine; leaving both readings simultaneously "frozen" is not, and
§14.1 should add one test that forces a same-`removed_at` collision (freeze the clock or issue two
removals in one process tick) and asserts the actual, specified tie-break behavior.

**[CONCERN] The double-fault "manual recovery required" outcome (§7) is distinguishable only by prose,
with no structured field for `--json` consumers.** §10.1's envelope fixes `error` to exactly
`{code, message}`. Both "rolled back cleanly" and "manual recovery required" are surfaced under the
identical `write_failed` code (by design, per §7), so a script driving `--json` output — the entire
point of shipping `--json` per §1/§3 — has no field to branch on except string-matching `error.message`,
which is exactly the fragile pattern this spec otherwise avoids everywhere else (stable `error.code`
values, no absolute paths in messages, etc.). This is a real gap for the one failure mode where automated
handling matters most (deciding whether to alert-and-continue vs. halt-and-manually-repair). Fix: add a
third `error` key (e.g. `manual_recovery_required: true|false`, or a `severity`/`recovery` enum) so
`--json` consumers can branch without parsing prose; keep `code` as `write_failed` for both to preserve
the existing §10.3 taxonomy.

**[NIT] §11's init scope-gate list has no explicit "first matching wins" ordering statement, unlike
§6.1's numbered list.** §6.1 is explicitly headed "(first matching failure wins)" with a numbered
sequence. §11's "Init scope gate (frozen)" is an unordered bullet list covering the same seven outcomes
(cross-client, cross-engagement, context, reference, same-engagement, unscoped, unknown-target). Nothing
states precedence, e.g. whether `target_not_found` (existence) is checked before scope classification is
even attempted (it logically must be, since you cannot classify an unregistered id's client/engagement),
or whether a first-match-wins discipline applies at all if a future edit adds an ambiguous case. Given
how carefully §6.1 pins this exact property, its absence here reads as an oversight rather than a
considered omission. Fix: add "(first matching outcome wins)" to §11's heading and, ideally, renumber the
bullets to make the existence check (`target_not_found`) explicitly first, matching §6.1's own ordering
discipline (`source_not_found` before any scope-dependent check).

## Disposition

BLOCK
