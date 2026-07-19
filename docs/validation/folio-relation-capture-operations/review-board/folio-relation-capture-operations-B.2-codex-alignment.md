---
id: folio-relation-capture-operations-B.2-codex-alignment
deliverable_id: folio-relation-capture-operations
phase: B.2
role: alignment
family: claude-sonnet
assigned_family: codex
actual_family: claude-sonnet
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Codex/OpenAI) blocked by route profile; ran claude-sonnet"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection]
---
> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session; external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Alignment review — folio-relation-capture-operations / B.2 / alignment (assigned codex)

## Method

Re-read the revised, still-frozen spec (`docs/specs/folio_relation_capture_operations_spec.md`),
this lens's own B.1 verdict
(`docs/validation/folio-relation-capture-operations/review-board/folio-relation-capture-operations-B.1-codex-alignment.md`),
the manifest (`frameworks/manifests/folio-relation-capture-operations.yaml`,
in particular §2's non-goals mirror, `scope.allowed_paths`, and
`composition_targets`), and — to check for regressions this lens's own B.1
findings wouldn't surface — the other three B.1 review-board artifacts (peer,
gemini-adversarial, product) and the just-completed B.2 product review.
`git status` confirms Phase C has not started (no `folio/*.py` or `tests/*.py`
paths touched; only spec/tracker/manifest/validation docs are untracked), so
this remains a pre-implementation, prose-only alignment pass. Confirmed the
historical `docs/specs/v1.7.0_folio_document_graph_operations_spec.md` is
byte-identical to `HEAD` (`git diff HEAD --stat` empty) and still states
"exactly three observable" origin classes at its §6.3 heading.

## B.1 closure confirmation

**Registry-corrupt policy pinned per command — CLOSED.** Spec §11 now adds a
"Registry-corrupt policy (per command, frozen)" paragraph: "The `init`
commands preserve `analysis init`'s existing recovery: a corrupt registry is
rebuilt from frontmatter and saved, now performed **inside the library
lock**. The `links add` / `links remove` mutation commands instead **refuse**
on a corrupt registry (`registry_corrupt`) and never rebuild — targeted edge
mutation must not silently mask corruption, whereas creation can safely
re-derive the index." This picks an explicit policy per command family,
states the rationale for the divergence, and additionally closes gemini's
adjacent B.1 CONCERN that the rebuild-and-save must run *inside* the lock (not
before it) — the "now performed inside the library lock" clause is new since
B.1 and directly answers that. §14.1's named-scenario list also now requires
both behaviors to be separately asserted by test.

**Fingerprint composition reconciled — CLOSED.** §9.4 now states unambiguously:
"The node `source_fingerprint` computation (`graph_projection._fingerprint`)
is **unchanged**: authorship-receipt identity is **not** folded into it.
Authoring an edge already changes the node's canonical relation set, which is
already folded into the fingerprint, so no separate provenance fold-in is
needed and pre-existing `source_fingerprint` values for untouched nodes are
preserved." This resolves the B.1 ambiguity by picking a side (unchanged) and
supplying a coherent justification: every code path that creates an
`authored_relationships` record necessarily also adds a new target to
`depends_on`/`draws_from` (§8.2: "An idempotent add of an existing edge adds
no record"), so the relation-set input to `_fingerprint` already moves whenever
authorship does — there is no case where authorship attaches without the
relation set also changing. The "byte-compatible... unchanged" claim in §9.4
is therefore now internally consistent rather than contradicted by an
un-stated composition change, and the peer B.1 CONCERN making the identical
point (§13 disclosure) is closed the same way (§13 need not disclose a
fingerprint-value change because none occurs).

**Ontology-doc edit bounded and governed — CLOSED.** §9.4's final bullet now
states: "`docs/architecture/Folio_Ontology_Architecture.md` receives **one
bounded, additive subsection** defining the four edge-origin classes and the
`authored_relationships` / `removed_relationships` provenance metadata. No
existing ontology content is rewritten." This is no longer silent on scope —
it names the exact content (four origin classes + the two receipt schemas),
constrains it to one additive subsection, and explicitly forbids rewriting
existing content, closing the "undirected edit to a load-bearing document"
failure mode this lens raised. The manifest's `allowed_paths` entry for this
file is now exercised by a concrete, bounded spec directive rather than a
merely-permissive path.

**`relationship_id` formula — unchanged and still correct; NIT was
plan-scoped, not spec-scoped.** §8.1 is byte-identical to the formula this
lens verified at B.1: `"sha256:" + hex(sha256(json.dumps([source_id, relation,
target_id, authoring_source], ensure_ascii=False,
separators=(",", ":")).encode("utf-8")))`. The B.1 NIT was about a *plan*
document's shorthand paraphrase drifting from this formula (`sort_keys=True`
without `ensure_ascii=False`/compact separators) — no such plan artifact is
in this deliverable's tracked scope to re-check, and the spec itself never
carried the drift, so there is nothing in the frozen spec text to fix. Not
reopened.

All four items this lens is responsible for closing are resolved cleanly, and
two adjacent findings from other B.1 reviewers (peer's registry-corrupt/lock
CONCERN and peer's fingerprint/§13 CONCERN) were closed as a side effect of
the same edits.

## Non-goal / scope-creep check

- **Cross-engagement-at-init does not become "no cross-engagement ever."**
  §11's new "Init scope gate (frozen)" refuses a same-client,
  different-engagement target at `init` time with
  `cross_engagement_requires_opt_in`, but `init` deliberately has no
  `--cross-engagement` flag of its own; the message "directs the operator to
  create the document and then author that edge with `folio links add
  --cross-engagement`." The opt-in path itself (§3.1, §6.1 rule 9) is
  untouched — same flag name, same semantics, same command. This closes the
  peer/gemini B.1 BLOCKER (init previously had *no* cross-client/
  cross-engagement gate at all, contradicting §12's "always refused") without
  overshooting into blocking cross-engagement authoring outright. Independently
  corroborated by the just-completed B.2 product review's "Cross-engagement-
  at-init refusal — confirmed actionable" section, which reached the same
  conclusion.
- **No version bump.** Non-goals (§2) still list "a package version bump; a
  git tag; a GitHub Release; PyPI publication; changes to the release
  workflow" as out of scope; nothing in the revision touches `pyproject.toml`
  (forbidden path in the manifest) or Folio's package version. The spec
  document's own frontmatter `version: "1.0"` is the spec's own doc version,
  not Folio's package version, and is unchanged from B.1.
- **Historical v1.7.0 spec untouched.** Confirmed above via `git diff` — no
  drift risk introduced by this round's edits.
- **No persisted graph artifact, no MCP mutation, no automatic backfill.** §12
  and §13 still carry these prohibitions unchanged; nothing in the revised
  §9/§11 text introduces a cache, sidecar, or backfill mechanism.
- **Manifest `allowed_paths` still cover every file the revised spec names**
  (`folio/managed_docs.py`, `folio/link_authoring.py`,
  `docs/architecture/Folio_Ontology_Architecture.md`, etc.) — no new path
  reference in the spec falls outside `scope.allowed_paths`.

No scope creep or non-goal contradiction found.

## New findings

**[CONCERN] The lock-scoped re-validation described in §7 still only re-checks source-id integrity and idempotency, not the full scope/flagged gate tree — the exact race gemini's B.1 adversarial review flagged as a BLOCKER does not appear closed by this revision.** §7 states: "after acquiring the lock, the registry is reloaded and the source frontmatter is re-read; **the source `id` integrity and the idempotency check** are re-evaluated under the lock before mutating. Because every Folio mutation serializes on this single lock, no concurrent Folio write can interleave..." The reasoning is sound for writes that occur *while* this command holds the lock, but it does not address the B.1 repro: a same-client `TARGET` is read and scope-classified *before* the lock is acquired; a second, independent Folio command (or `folio refresh`) that also takes the lock re-scopes `TARGET` to a different client and completes *before* this command acquires the lock. That second command's write is fully serialized and non-interleaved — the problem is that this command's *decision* (same-client, no `--cross-engagement`/`--include-flagged` needed) was made from data read before the lock, and the lock-scoped re-check only re-verifies `source` id match and idempotency, not the `target`'s scope/flagged classification, against the freshly-reloaded registry it explicitly says it reloads. This is not a new defect I am introducing scope for — it is gemini-adversarial's B.1 BLOCKER #2, still open in the text a second design round later, and it bears directly on §12's frozen "Cross-client additions are always refused" guarantee this lens is chartered to check. I am rating it CONCERN rather than re-asserting BLOCKER because (a) determining the adversarial severity call is properly that lens's own B.2 pass running in this same round, and (b) the window requires a second lock-holding writer to complete entirely inside a narrow pre-lock gap, which is real but not demonstrated against ordinary single-operator CLI usage. Fix (unchanged from B.1's suggestion): either hold the lock across the entire validate-through-mutate sequence, or re-run the full scope/flagged gate (not just id-match) against the freshly-reloaded registry immediately after lock acquisition.

**[NIT] No acceptance-criteria line requires the write-path `previous_origin` computation (§8.3) and the read-path `_classify_origin`/`graph explain` precedence (§9.2) to agree on the same edge.** Carried over from peer's B.1 CONCERN (4-way precedence "necessarily implemented twice"). §9.2's precedence order is stated once and unambiguously, but §14.1's named-scenario list (the paragraph added specifically to close B.1 findings) does not include a cross-consistency test of the form "record `graph explain`'s `origin_class` for an edge, remove it, assert the removal receipt's `previous_origin` matches." This is a test-coverage completeness gap rather than a spec self-contradiction — the design text itself is consistent — so it does not change this review's disposition, but it is worth folding into whichever B.2/B.3 pass owns closing peer's residual items.

## Disposition

APPROVE-WITH-FIXES
