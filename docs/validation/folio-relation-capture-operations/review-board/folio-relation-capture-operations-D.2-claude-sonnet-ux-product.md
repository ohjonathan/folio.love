---
id: folio-relation-capture-operations-D.2-claude-sonnet-ux-product
deliverable_id: folio-relation-capture-operations
phase: D.2
role: product
family: claude-sonnet-ux
assigned_family: claude-sonnet-ux
actual_family: claude-sonnet
provider_limited_fallback: false
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection, direct-run]
---

# Product review — folio-relation-capture-operations / D.2 / product

## Method

This is a first-implementation-round operator-experience pass over the
implemented commands on `agent/relation-capture-operations` (37 files,
+5286/-153 vs `origin/main`). Read the frozen spec's UX-relevant sections
(§3, §10.1, §10.3, §11), `README.md`, and `CHANGELOG.md`. Built a disposable
scratch library outside the repo and drove every command through
`.venv/bin/python -m folio -c <scratch>/folio.yaml ...` (both human and
`--json` modes) rather than only reading `--help` text, to see the actual
strings an operator would see: happy-path add/remove, the idempotent no-op,
cross-client refusal, cross-engagement refusal and opt-in, an unknown-title
(vs. id) target, an empty `--reason`, a self-link, `analysis init` /
`deliverable init` (including their flagged-workflow note, cross-client and
cross-engagement refusal at init, and an unknown-target error), and a
same-source/target-both-flagged case. Also ran `folio links add/remove
--help`, `folio analysis init --help`, `folio deliverable init --help`, and
`folio links --help` / `folio deliverable --help` verbatim.

## What works well

- **Direction is stated inline on every success line, closing the direction-confusion risk spec §4 calls out.** `✓ Added depends_on: AcmeCo_e1_analysis_sizing --depends_on--> AcmeCo_e1_context_ddq (origin: operator_authored)` shows source, relation, and target in stored-direction order in a single line — an operator does not have to infer or remember which side is which.
- **No-op wording is clearly distinguished from a real change, and is more specific than the frozen example.** `• No change: depends_on edge to 'AcmeCo_e1_context_ddq' already present` (add) vs. `• No change: depends_on edge to 'AcmeCo_e1_context_ddq' not present` (remove) both name the relation and target, which is more actionable than the spec's own generic example text (`• No change: edge already present`).
- **Opt-in gate errors name the exact flag, verified live, not just by reading `--help`.** `cross_engagement_requires_opt_in`: "...pass --cross-engagement to author this relation." `flagged_input_requires_opt_in`: "...pass --include-flagged to author this relation." An operator who hits either refusal has the fix in the same line, no `--help` round-trip required.
- **`links add`/`links remove`'s own `source_not_found`/`target_not_found` messages correctly warn about the exact-id-vs-title trap in the message itself**, e.g. `target id 'Sizing Title Not Id' is not registered (exact registered ids only; no title matching).` — this directly defuses the trap that `graph explain/path/affected` resolve titles fuzzily while these write commands do not, exactly as spec §10.3 requires.
- **The flagged-workflow note appears verbatim in both human and `--json` output for both init commands, closing the B.1/B.2 "surprise flagged-input refusal" concern.** Live `deliverable init` output: `Note: this document is review_status: flagged; author edges from it with \`folio links add ... --include-flagged\`.` — and the `--json` envelope carries the identical string in `result.flagged_note` plus `result.review_status: "flagged"`. An operator who creates a document and immediately tries to link from it will have already been told why the very next `links add` will need `--include-flagged`.
- **Cross-engagement refusal at init gives a concrete two-step recovery rather than a dead end.** `deliverable init memo --draws-from AcmeCo_e2_analysis_other` → `target '...' is in a different engagement of the same client; create the document, then author this relation with \`folio links add --cross-engagement\`.` This is copy-pasteable next-step guidance, not just a refusal.
- **`--help` text for all four command surfaces is substantive, not boilerplate.** `links add --help` states the exact-id contract, the never-reversed direction, and the idempotent-no-op behavior in the description body, not buried in an option help string. `analysis init --help` and `deliverable init --help` both spell out which direction `--depends-on`/`--draws-from` store relative to "THIS" document — the single most likely point of operator confusion for a directional relation with a symmetric-looking flag name.
- **`README.md`'s new "Normal relation-capture workflow" pipeline diagram** (`analysis init / deliverable init → links add / links remove → graph explain/path/affected`) gives an operator a map of how the four command surfaces relate before they read any single command's docs, and the `folio links` section correctly separates "author directly" from "review machine proposals" — matching the CLI's own restructured group help.
- **Human-mode output never leaks an absolute path**, confirmed live across every error and success case exercised (all paths shown are library-relative, e.g. `acmeco/e1/deliverable/deck/....md`).

## Findings

**[CONCERN] The exact-id-vs-title trap is defended inconsistently between the two command families that both hit `target_not_found` — `links add`/`remove` warn about it, `analysis init`/`deliverable init` don't.** Verified live: `folio deliverable init memo --draws-from does_not_exist_id --json` → `"message": "Unknown input document(s): does_not_exist_id"`. Compare to `folio links add ... "Sizing Title Not Id" ...` → `target id 'Sizing Title Not Id' is not registered (exact registered ids only; no title matching).` An operator who supplies a document *title* instead of an *id* to `--draws-from`/`--depends-on` at init time gets no hint that ids (not titles) are required — the exact same trap spec §10.3 was written to close for `links add`/`remove`, reopened for the two commands where an operator is arguably more likely to be improvising a relation for the first time (at document-creation time, before they've necessarily looked up an exact id). Suggested fix: route the `analysis init`/`deliverable init` unknown-target message through the same "exact registered ids only; no title matching" phrasing `links add`/`remove` already use, or at minimum append it as a second sentence when wrapping the legacy `ValueError` at the CLI layer (`folio/cli.py`'s `analysis_init_cmd`/`deliverable_init_cmd` `except ValueError` handlers).

**[CONCERN] `result.scope`'s meaning is not consistent across the shared envelope, which will confuse anyone scripting against `--json` output across command surfaces.** `folio links add ... --json` emits `"scope": "in_engagement"` (one of a small closed set describing the *target's* classification relative to the source). `folio analysis init ... --json` emits `"scope": "AcmeCo/e1"` (the *new document's own* `client/engagement`, with no relationship to the target-classification enum at all). Both live under the identical key name in the identical envelope shape (`schema_version`/`command`/`ok`/`result`/`error`), so an integrator who writes `if result["scope"] == "cross_engagement": ...` against `links add` output and then reuses the same check against `deliverable init` output will silently never match, with no error to signal the field means something different here. This is the same underlying implementation choice the alignment lens flagged against spec §10.1's literal text; from a pure operator/integrator-experience angle it is worth calling out separately because the failure mode is silent (a script keeps running, it just never detects the condition it was checking for) rather than a visible error. Suggested fix: rename the init-only field (e.g. `result.document_scope`) so the same key never carries two different value spaces, or document the divergence explicitly in §10.1 and in each command's `--help`.

**[NIT] Minor subject-verb agreement bug in the flagged-gate message when both source and target are flagged.** Live: `source and target is flagged (review_status: flagged); pass --include-flagged to author this relation.` — "source and target *is* flagged" should be "*are* flagged." Cosmetic only; the message is still fully actionable (names the flag, states the reason) and the single-endpoint case ("source is flagged" / "target is flagged") is grammatically correct. `folio/capture.py`'s `_flagged_gate`: `f"{' and '.join(which)} is flagged (review_status: flagged); ..."` — change to conditionally use "is"/"are" based on `len(which)`.

**[NIT] `deliverable init --authority`'s default is legible in `--help` but the *consequence* of overriding it is not stated until read time.** `--help` correctly shows `[default: captured]` and the choice set, and the description body explains subtypes and the DRAFT scaffold, but does not restate the spec's own framing that "a higher authority requires an explicit `--authority`" as a deliberate friction (the option help text reads as a plain default, not as a guardrail). An operator skimming `--help` could pass `--authority decided` without realizing this is meant to require conscious intent. Low severity — the flag is discoverable and its choices are self-explanatory (`captured|analyzed|aligned|decided` reads as an escalating scale) — but a one-clause addition to the option help (e.g. "higher tiers should be set deliberately, not by habit") would make the guardrail's *intent* visible at the point of use, not just in the spec/README.

**[NIT] `folio links --help`'s two-surface framing is excellent, but the per-command help for `add`/`remove` does not cross-reference `review`/`confirm`/`status` (or vice versa) for an operator who lands on the wrong one.** An operator who runs `folio links confirm <id>` expecting it to accept a `depends_on` proposal (there being none, since `enrich` never proposes `depends_on`/`draws_from`) gets whatever `confirm`'s own validation says, not a redirect to `links add`. This is speculative — I did not reproduce a concrete confusing error text for this case — so it is a NIT rather than a CONCERN; the group-level help (`folio links --help`) does state the "operator-authored via add/remove, never auto-proposed" distinction, which substantially mitigates this already.

## Disposition

APPROVE-WITH-FIXES
