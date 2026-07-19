---
id: folio-relation-capture-operations-B.2-claude-sonnet-peer
deliverable_id: folio-relation-capture-operations
phase: B.2
role: peer
family: claude-sonnet
assigned_family: claude-sonnet
actual_family: claude-sonnet
provider_limited_fallback: false
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection]
---

# Peer review — folio-relation-capture-operations / B.2 / peer

Scope: round-2 design-correctness and internal-consistency review of the
revised spec (`docs/specs/folio_relation_capture_operations_spec.md`) against
the B.1 peer verdict
(`docs/validation/folio-relation-capture-operations/review-board/folio-relation-capture-operations-B.1-claude-sonnet-peer.md`)
and the current codebase (`folio/links.py`, `folio/graph_projection.py`,
`folio/analysis_docs.py`, `folio/tracking/registry.py`). No implementation
exists yet (`folio/managed_docs.py` / `link_authoring.py` / `capture.py` /
`deliverable_docs.py` / `envelope.py` remain absent), so this is again a
pre-implementation design review; no tests were run.

## B.1 closure confirmation

- **[BLOCKER] Cross-client scope gate absent at managed-doc creation** —
  **RESOLVED.** §11 "Init scope gate (frozen)" now routes every
  `--draws-from`/`--depends-on` target supplied to `deliverable init` /
  `analysis init` through `cross_client_forbidden` (undisclosed),
  `cross_engagement_requires_opt_in` (directing the operator to
  `folio links add --cross-engagement` post-creation), `target_unscoped`, and
  `target_not_found`, matching §12's "always refused" claim and closing the
  gap `folio/analysis_docs.py:resolve_input_entries`'s existence-only check
  carried forward.

- **[CONCERN] `relationship_id` on removal underspecified for non-`operator_authored` `previous_origin`** —
  **RESOLVED.** §8.3 now states explicitly: reuse the matching
  `authored_relationships` record's `relationship_id` if one exists,
  otherwise mint via §8.1 with `authoring_source = removal_source`
  ("folio links remove"). Deterministic for all four `previous_origin` values.

- **[CONCERN] Scope gate: registry-cached vs. frontmatter-authoritative client/engagement left ambiguous** —
  **PARTIALLY RESOLVED — ambiguity closed, but the underlying risk the
  ambiguity was masking is now explicit and unmitigated.** §7's new "Scope
  classification (leak-safe, registry-indexed)" paragraph pins the answer:
  the scope gate reads client/engagement/type from the **registry index only**
  for both endpoints, never target frontmatter, "so no target metadata can
  leak." That's a real answer to "which source of truth" — but it is the
  opposite choice from the one the shipped read-path code makes for the same
  fields, for the same stated reason. See New Finding 1 below; I am treating
  the *ambiguity* as closed but flagging the *choice* as a new, substantive
  concern rather than silently accepting it as fully resolved.

- **[CONCERN] Atomic-rollback restore write's own atomicity unspecified** —
  **RESOLVED.** §7 now says the failure-path restore itself is "atomically"
  applied, and additionally splits the outcome into two distinctly-worded
  cases ("rolled back cleanly" vs. "manual recovery required" for a
  double-fault), closing both the original gap and the suggested fix.

- **[CONCERN] Dual implementation of 4-way origin precedence (read-path `_classify_origin` vs. write-path `previous_origin`) has no cross-consistency acceptance test** —
  **NOT RESOLVED.** §9.2 now states one canonical precedence description that
  both paths should presumably follow, which reduces drift risk, but neither
  §14.1's general acceptance-criteria paragraph nor its "Additional named
  scenarios required by the B.1 design review" paragraph adds the suggested
  test (run `graph explain`, record `origin_class`, remove the edge, assert
  the removal receipt's `previous_origin` matches). This B.1 concern remains
  open; see New Finding 3.

- **[CONCERN] `source_fingerprint` value-change on authorship not disclosed in §13** —
  **RESOLVED, and correctly grounded.** §9.4 now states the fingerprint
  computation is unchanged and authorship identity is deliberately *not*
  folded in, because authoring a relation already perturbs the node's
  canonical relation set, which the fingerprint already covers. Verified
  against `graph_projection._fingerprint` (lines 285-324): for source-backed
  entries it returns `entry.source_hash` unconditionally (relations/receipts
  never enter it), and for source-less entries (analysis/deliverable — the
  only types `depends_on`/`draws_from` are authored on) it hashes
  `relations` and only the `confirmed_relationships`-derived `receipts` dict
  (never `authored_relationships`). The claim holds exactly as written; no
  §13 migration note is actually needed, so its absence is correct, not an
  oversight.

- **[NIT] "No graph inputs remain" ambiguous (dangling vs. absent target)** —
  **RESOLVED.** §7 now states explicitly: the field is removed only when the
  union of *current canonical* targets is empty; a dangling-but-listed target
  keeps `input_fingerprint` present so `graph doctor` can surface the
  staleness. This is a different resolution than the one I suggested in B.1
  but it fully removes the ambiguity.

## New findings

**[CONCERN] Registry-index-only scope classification (§7, §11) reintroduces the exact staleness gap the codebase's own read-path precedent was built to close, contradicting §12's frozen "always refused" claim — and a leak-safe alternative already exists in this codebase.**
§7 commits the write-path scope gate to reading an endpoint's
client/engagement/type from the registry index only, explicitly to avoid
disclosing target frontmatter on refusal. But `graph_projection.py` (lines
447-450, 485-497) implements the *opposite* choice for the same fields, with
an explicit comment: "frontmatter is authoritative for client / engagement
(registry can be stale...); the effective class is the most restrictive of
the registry and frontmatter classifications so a document that is
cross-client by EITHER source is redacted." `links.py:_resolve_target_flagged`
(lines 90-117) carries the identical rationale for `review_status`. If a
target's frontmatter is manually re-scoped (or its `review_status` changed)
without an intervening `folio refresh`, `graph explain`/`graph path` would
correctly redact/exclude it as cross-client or flagged — but `folio links
add`/`folio deliverable init`/`folio analysis init`, reading only the
(stale) registry index, would silently treat it as same-client / not-flagged
and admit the edge. This directly falsifies §12's unconditional "Cross-client
additions are always refused" under an ordinary, undramatic precondition
(edit-then-forget-to-refresh), which is exactly the scenario the existing
code's own comments were written to guard against.
Critically, the "leak-safety" rationale for avoiding frontmatter doesn't hold
up against the codebase's own proof: `build_projection` already reads a
*potentially*-cross-client target's frontmatter to classify it, then
discards the read values and materializes only a redacted stub once
cross-client is confirmed (lines 469-472, 493-496) — i.e., "read for
classification, never expose the value" is a pattern this codebase already
implements safely. The new write path doesn't need to give up
staleness-robustness to get leak-safety; it can read target frontmatter for
classification and still only ever put the operator-supplied `TARGET_ID` and
source scope in the refusal message (§6.1 rule 9's own disclosure
constraint), exactly as `build_projection` already does for graph output.
Suggested fix: change §7 to classify each endpoint by the *most restrictive*
of registry-index and frontmatter (mirroring `_scope_class` / `build_projection`
verbatim), while keeping the existing message-content constraint (never echo
target frontmatter fields) — this gets both properties instead of trading one
for the other. At minimum, if the registry-index-only choice is kept
deliberately, §12's "always refused (frozen)" needs an explicit caveat
disclosing it is conditional on registry currency, and the non-goals list
(§2) should note this residual gap rather than implying the guarantee is
unconditional.

**[CONCERN] "Re-validation under the lock" (§7) does not re-run the scope gate, flagged gate, or target-existence check, leaving a pre-lock TOCTOU window that `init`'s ordering appears to avoid.**
§7 states the scope gate (§6.1 rule 9) and flagged gate (rule 10) apply "only
for a genuinely new edge" and are evaluated as part of the initial,
sequential first-matching-failure walk (§6.1) — which, per §7's own
"Mutation behavior" ordering (lock acquired only "before the frontmatter is
re-read and the mutation is applied"), happens *before* the lock is taken.
The lock re-check is then explicitly scoped: "the source id integrity and the
idempotency check are re-evaluated under the lock before mutating" — scope,
flagged, and target-existence are conspicuously absent from that list. Since
another Folio process can hold and release the lock entirely within this
command's own pre-lock validation window (the two commands only fail to
interleave once *both* are inside their locked sections), a target that was
same-client/unflagged/present at the moment of the pre-lock scope check could
become cross-client, flagged, or deleted by a concurrent Folio write that
completes before this command acquires the lock — and the stale decision
would still be committed, since only id-integrity and idempotency get
rechecked. This is a narrower, but real, instance of the same class of gap as
the finding above. Note the asymmetry: §11 describes `init`'s transaction as
taking "the library lock for the whole transaction... validates every
supplied relation target ID against the registry and applies the scope gate
before any write" — read literally, `init`'s scope gate runs *inside* the
lock, which would not have this exposure, while `links add`/`remove`'s does
not. The spec should state whether this asymmetry between `init` and `links
add`/`remove` is intentional, and if `links add`'s scope/flagged gates are
meant to be re-validated under the lock too, say so explicitly the way it
does for id-integrity and idempotency.

**[CONCERN, carried from B.1, still open] No acceptance criterion pins agreement between `graph explain`'s `origin_class` and a subsequent removal's `previous_origin` for the same edge.**
See B.1 closure confirmation above — §9.2 states one canonical precedence but
§14.1 was not extended with the specific cross-consistency test B.1
suggested. Given `_classify_origin` (read path, over a full `Projection`) and
the planned `previous_origin` computation (write path, over a single
document's own frontmatter, presumably in the new `link_authoring.py`) are
necessarily two separate call sites, this is still worth pinning as a named
scenario rather than trusting prose-level precedence agreement to guarantee
implementation agreement.

**[NIT] §7's "an endpoint's client / engagement / type... come from the registry index" reads as if it also covers the source's `type`, which the very next sentence says comes from frontmatter instead.**
The two sentences are consistent on close reading — the registry-indexed
`type` is the *target's* type (used only to recognize a globally-scoped
`reference` or same-client no-engagement `context` target in the scope gate),
while "source type and id integrity are validated from the source
frontmatter" is about the *source's* type (`source_type_invalid`, §6.1 rule
5). But putting "type" in both sentences, for opposite sources of truth, one
sentence apart, invites an implementer to conflate the two. Suggested fix:
say "the target's client / engagement / type" explicitly in the first
sentence.

**[NIT] §10.1's `result` contract requires "a scope disclosure" without defining its field name or shape.**
Every other `result` component in that sentence (source/created id, relation,
target, `changed`, origin/`previous_origin`, output path) is named precisely
enough to test against; "a scope disclosure" is not — is it a
`result.scope_class` string mirroring the four-way classification
(`in_scope`/`cross_engagement`/`unscoped`/global-`reference`), present on
every success response, or only on some? Worth pinning the exact key and
whether it appears on refusals too (where it would presumably need to obey
the same non-disclosure constraint as the error path).

## Disposition

APPROVE-WITH-FIXES
