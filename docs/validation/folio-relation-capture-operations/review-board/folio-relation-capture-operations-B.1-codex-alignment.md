---
id: folio-relation-capture-operations-B.1-codex-alignment
deliverable_id: folio-relation-capture-operations
phase: B.1
role: alignment
family: claude-sonnet
assigned_family: codex
actual_family: claude-sonnet
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Codex/OpenAI) blocked by route profile (.llm-dev/routes.yaml cross_provider_boundary: forbid); ran claude-sonnet"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection]
---
> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session; external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Alignment review — folio-relation-capture-operations / B.1 / alignment (assigned codex)

## Method

Read the frozen spec (`docs/specs/folio_relation_capture_operations_spec.md`), the
controlling plan, the manifest (`frameworks/manifests/folio-relation-capture-operations.yaml`),
the pre-A proposal review, the frozen v1.7.0 graph-operations spec (§6.3, §10),
`docs/architecture/Folio_Ontology_Architecture.md` §6, and the current
`folio/graph_queries.py`, `folio/graph_projection.py`, `folio/links.py`,
`folio/analysis_docs.py`, `folio/tracking/registry.py`, and `folio/digest.py` to
verify the spec's line-level claims against the real repository state (this is
pre-implementation, Phase B.1, so the spec was checked against the *current*
code it says it will change, not against not-yet-written Phase C code).

## Findings

**[CONCERN] Registry-corrupt recovery semantics are unspecified for the new `deliverable init` command** — `folio/analysis_docs.py:110-112` shows the *existing* `analysis init` silently rebuilds and re-saves the registry on `_corrupt`. The plan's "Key decisions" section calls this out explicitly as intentional, backward-compatible behavior, and states link mutations must never do this (spec §6.1 item 1: `registry_corrupt` — "never auto-rebuilt"). The spec's §11 ("Managed document creation") describes one *shared* `create_managed_document` core for both `deliverable init` (brand new, no backward-compat constraint) and hardened `analysis init`, but never states which recovery policy the shared core uses, and §10.3's stable-error-code list presents `registry_corrupt` as if it applies uniformly across all four commands without noting that `analysis init`/`deliverable init` may never actually surface it. Failure scenario: Phase C either (a) makes `deliverable init` silently rebuild on a corrupt registry — a materially riskier default for a brand-new writer than the refuse-first posture the rest of the spec establishes for `links add/remove` — or (b) makes it refuse, diverging from its sibling `analysis init` despite sharing the same core, and no test in §14.1 is worded to catch either outcome as wrong because the spec itself never picks one. Fix: add one sentence to §11 (or a new §11.x) pinning `deliverable init`'s and hardened `analysis init`'s registry-corrupt policy explicitly (e.g., "the shared core preserves `analysis init`'s existing rebuild-on-corrupt recovery for both commands" or the opposite), and note the resulting behavioral divergence from `links add/remove` if any.

**[CONCERN] §9.4's "byte-compatible… only additive change" claim is not reconciled with the node fingerprint's planned composition change** — `folio/graph_projection.py:285-319` (`_fingerprint`) computes a source-less node's `source_fingerprint` from node fields, canonical relations, and *matching confirmation-receipt identity fields* — mirroring the frozen v1.7.0 §6.1 wording "matching confirmation-receipt identity fields only." The plan's own "Residual risks" section states: "`_fingerprint` payload gains authorship identity → `source_fingerprint` changes for source-less nodes (acceptable under the 1.1 bump; no test pins it)" — i.e., an analogous `authored_relationships` bucket is expected to be folded into `_fingerprint`. The frozen spec's §9.4, however, asserts "the only additive change is the new origin-class value and the identity-only `authorship` edge field," with no mention of a fingerprint-composition change, and offers no extension language for the v1.7.0 §6.1 "…only" wording the way it correctly does for the origin-class count and `schema_version`. Failure scenario: an implementer reads §9.4 literally and does *not* touch `_fingerprint`, so a source-less node's `source_fingerprint` is silently blind to whether its edges are operator-authored — or an implementer *does* fold authorship in (per the plan) and produces output that contradicts the spec's own "byte-compatible" claim, with no acceptance-criteria test in §14.1 that would catch the discrepancy either way. Fix: add one line to §9.4 explicitly stating whether `source_fingerprint`/`_fingerprint` composition is extended to fold in matching authorship-receipt identity fields (mirroring the existing confirmation-receipt handling), analogous to how the origin-class and `schema_version` extensions are documented.

**[CONCERN] Manifest-scoped `Folio_Ontology_Architecture.md` edit is anticipated but ungoverned by the spec** — the manifest's `scope.allowed_paths` includes `docs/architecture/Folio_Ontology_Architecture.md`, and its `composition_targets` entry for the v1.7.0 spec explicitly distinguishes "cites but does not rewrite," implying edits to the ontology doc are expected elsewhere. The plan's "Documentation" section explicitly directs updating "ontology/architecture docs where the authorship metadata + origin class need defining." The frozen spec, however, never states what (if anything) must change in `Folio_Ontology_Architecture.md` — neither in its body nor in the §14 acceptance criteria. Failure scenario: this is exactly the kind of allowed-but-unspecified edit surface the alignment lens is meant to catch — either nothing gets updated (a real doc-completeness shortfall, since §6.3/§12 of that architecture doc currently describe only the pre-existing relationship/receipt model) or Phase C makes undirected edits to a load-bearing architecture document with no spec-level acceptance criterion to review them against. Fix: add a line to spec §9 or §14 stating explicitly whether/what `Folio_Ontology_Architecture.md` changes are required (e.g., extending §6.3/§12.7 to define `operator_authored` and the `authored_relationships`/`removed_relationships` receipt fields), or state the allowed-path entry is precautionary and no edit is required.

**[NIT] Plan's `mint_relationship_id` description drifts from the frozen spec's exact hash formula** — the plan (Architecture: new modules) describes `folio/link_authoring.py`'s primitive as `"sha256:"+sha256(json.dumps([...], sort_keys=True))`, while spec §8.1 freezes `json.dumps([source_id, relation, target_id, authoring_source], ensure_ascii=False, separators=(",", ":")).encode("utf-8")`. On a JSON *array* `sort_keys` is a no-op, but the default vs. compact separators still differ, so an implementer copying the plan's shorthand verbatim would produce a different (still internally-consistent, but spec-noncompliant) `relationship_id` value than the one the frozen spec pins. This has no functional impact on correctness (the identifier only needs internal stability) but is worth reconciling in the plan/implementation notes so Phase C copies the spec's exact formula rather than the plan's paraphrase.

## Alignment checks that passed cleanly

- CLI grammar (spec §3) matches the plan and the manifest's cardinality assertion exactly (`folio links add/remove`, `folio deliverable init`, `folio analysis init`); confirmed `folio analysis init` and the `links` group already exist as Click groups/commands in `folio/cli.py`, and `deliverable` is correctly treated as new.
- All 13 stable error codes referenced in the spec body (§6.1, §6.2, §7) exactly match the §10.3 enumeration — no missing or orphaned codes.
- The graph schema 1.0→1.1 bump is documented as an extension (§9.4), and the historical v1.7.0 spec file was confirmed unmodified (still states "exactly three observable" origin classes and `schema_version 1.0`).
- Non-goals (§2) are a faithful superset of the pre-A proposal's and manifest's non-goal lists; no evidence of scope creep (no MCP mutation, no version bump conflated with the graph-JSON `schema_version`, no cache/sidecar, no corpus publication) or shortfall.
- Relationship direction (§4) and identifier-safety (§5) rules match `Folio_Ontology_Architecture.md` §6.1/§6.3 exactly (`depends_on`/`draws_from` direction and "frontmatter is the source of truth"), and correctly impose a *stricter* exact-ID-only rule for writes than the existing exact-title fallback the frozen v1.7.0 spec allows for reads.
- Receipt schemas (§8) are internally consistent with the classification precedence (§9.2) and the plan's link-authoring design; `previous_origin` enumerates exactly the four origin classes.
- The mutation-envelope `schema_version: "1.0"` vs. graph-envelope `schema_version: "1.1"` distinction (§10.1) is explicit and coherent, and does not collide with any existing schema constant.
- Cross-checked several plan-cited line numbers against the real files (`folio/links.py:439` canonical-sort call, `folio/tracking/registry.py:157` source-less whitelist, `folio/cli.py:2939`/`:1585` `_emit_graph_result`/`refresh` skip branches, `folio/digest.py:1112` `draws_from` write with no authorship receipt, `folio/analysis_docs.py`'s existing non-atomic/unlocked/rebuild-on-corrupt `create_analysis_document`) — all confirmed accurate.

## Disposition

APPROVE-WITH-FIXES
