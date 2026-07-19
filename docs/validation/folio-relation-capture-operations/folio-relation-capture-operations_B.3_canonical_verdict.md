---
id: folio-relation-capture-operations_B.3_canonical_verdict
deliverable_id: folio-relation-capture-operations
phase: B.3
role: meta-consolidator
family: claude-opus
status: completed
consolidates: [B.1, B.2]
review_mode: provider-limited-fallback
strict_p3_certified: false
---

# B.3 canonical design verdict — folio-relation-capture-operations

Consolidates the B.1 and B.2 design-review rounds (peer, alignment, adversarial,
product). Review ran under the documented **provider-limited fallback**: the
alignment (codex) and adversarial (gemini) seats were performed by independent,
isolated Claude-family sessions because the route profile forbids cross-provider
transmission of this private repository's content. Strict P3 is **not** certified;
maintainer PR review is the gate. See `external_provider_blockage.md`.

## Round dispositions

| Round | peer | alignment | adversarial | product |
|-------|------|-----------|-------------|---------|
| B.1 | BLOCK | APPROVE-WITH-FIXES | BLOCK | APPROVE-WITH-FIXES |
| B.2 | APPROVE-WITH-FIXES | APPROVE-WITH-FIXES | BLOCK | APPROVE-WITH-FIXES |

Every BLOCK-severity finding was resolved by a spec amendment before this
consolidation; the B.2 adversarial BLOCK ("scope from registry index is
bypassable") drove the most important change and is now closed (see B-2 below).

## Blockers raised and their resolution (all CLOSED)

- **B-1 — Init commands lacked a cross-client gate** (B.1 peer + adversarial).
  `analysis init` / `deliverable init` validated only target-ID existence,
  contradicting the frozen "cross-client additions are always refused" invariant
  and the "no cross-client authoring" non-goal.
  *Resolution:* spec §11 now applies a full init scope gate in the shared
  `create_managed_document` core — cross-client refused (both commands),
  cross-engagement refused with a redirect to `links add --cross-engagement`,
  context/global-reference/same-engagement allowed, unknown → `target_not_found`.

- **B-2 — Scope classification was registry-indexed and bypassable** (B.2
  adversarial, echoed by B.2 peer + alignment). Using the registry index for
  client/engagement contradicted the codebase's frontmatter-authoritative
  precedent (`graph_projection`, `links._resolve_target_flagged`) and could be
  defeated by ordinary registry staleness — no concurrency required.
  *Resolution:* spec §7 now reads client/engagement/type/review_status from
  **frontmatter** (authoritative), evaluated under the lock, using the
  projection's **redact-after-classify** pattern so cross-client refusal reads
  the target's frontmatter to decide but leaks none of it in the error/result.

- **B-3 — TOCTOU: gates ran before the lock** (B.1 + B.2 adversarial).
  *Resolution:* spec §7 now performs all **write-gating** decisions (id
  integrity, idempotency, scope, flagged) under the lock for a real change;
  no-ops remain lock-free. The pre-existing unlocked writer
  (`folio/converter.py`) is documented as a known limitation, not silently
  assumed away.

- **B-4 — Atomicity double-fault + wrong power-loss claim** (B.1 + B.2
  adversarial). The original text conflated clean rollback with a double-fault
  and wrongly claimed `folio refresh` heals a stale `modified`.
  *Resolution:* spec §7 distinguishes `recovery: "rolled_back"` vs
  `recovery: "manual_required"` (both `write_failed`, structured `--json`
  signal), and states the power-loss `modified` staleness is a benign
  non-authoritative cache that self-corrects on the next mutation —
  `reconcile_from_frontmatter` is explicitly noted to not reconcile `modified`.

## Concerns folded into the spec (CLOSED)

- `relationship_id` for removal receipts on legacy edges — deterministic
  mint/reuse rule pinned (§8.3).
- Removal-receipt cleanup scoped by `(relation, target_id)`, ordering tiebreak
  by stable sort (§8.3).
- Fingerprint **not** folded into `source_fingerprint`; schema-1.1
  byte-compatibility claim now accurate (§9.4).
- Fingerprint recompute is scalar-safe (never character-splits a legacy scalar)
  and prunes only on empty union (§7).
- Registry-corrupt policy pinned per command (init rebuilds inside the lock;
  link mutations refuse) (§11).
- `error.message` never contains absolute paths (§10.1); opt-in messages name
  their flag; `source/target_not_found` note exact-ID-only (§10.3).
- No-op vs real-change human wording frozen (§10.1); `result.scope` value set
  defined (§10.1).
- Ontology-doc edit bounded to one additive subsection (§9.4).
- Init flagged-workflow note text frozen in human + `--json` output (§11).
- New acceptance tests added for: init cross-client/cross-engagement refusal,
  per-command registry-corrupt behavior, receipt cleanup scoping, deterministic
  removal `relationship_id`, no-absolute-path errors, flag-naming messages,
  no-op wording, frozen-corpus-has-no-authorship guard, read/write origin
  cross-consistency, and stale-registry-vs-frontmatter scope correctness (§14.1).

## Preserved blockers

None — all B.1/B.2 blockers are closed by spec amendment.

## Disposition

**APPROVE** — proceed to Phase C (implementation) against the amended spec. The
design is internally consistent with the codebase, upholds the frozen graph
contract and privacy/scope invariants, and preserves the two existing
origin-class fixtures and all 14 frozen Tier-4 scenarios (none carry authorship
receipts). Provider-limited fallback is disclosed; strict P3 is not certified.
