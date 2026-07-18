---
id: folio-latest-model-policy-v1-6-0-B.1-codex-peer
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.1
role: peer
family: codex
evidence_labels_used:
  - direct-run
  - static-inspection
status: completed
provider_limited_fallback: true
strict_p3_gap: "Tenant policy blocks external-family repository review; Codex is the authorized same-provider fallback."
canonical_p3_evidence: false
fallback_authorization_ref: "frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:460-488"
---

# Peer Review — folio-latest-model-policy-v1-6-0 / B.1 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:460-488`.
> Strict-P3 gap: `Tenant policy blocks external-family repository review; Codex is the authorized same-provider fallback.`
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Completeness check

The specification covers the full requested surface and resolves the primary,
fallback, degraded-output, credential-cohort, packaging, and truncation
contracts. Three implementation details remain underspecified: the setup merge
precedence matrix, the exact env-file writer/parser round trip, and the complete
shape of the promised stable JSON check records.

## 2. Diagram-prose cross-reference

| Diagram component | In prose? | Prose component | In diagrams? |
|---|---|---|---|
| Config and cohort resolver | yes | §4.2 | yes |
| Provider adapters and policy | yes | §§4.1, 4.3 | yes |
| Command preflight | yes | §§4.4–4.6 | yes |
| Setup publisher | yes | §4.7 | yes |
| Converter and ingest pipelines | yes | §4.6 | yes |
| Setup-to-preflight edge | inconsistent | §4.7 requires only candidate model preflight; §4.4 defines source/local-capability command preflight | diagram routes setup through command preflight |

## 3. Quality assessment

The design has a strong central abstraction: one immutable report freezes
credentials, provider clients, usable fallbacks, and the run/skip/fail decision.
That maps well to the existing prepared-client seams in
`folio/pipeline/analysis.py:1132-1144` and
`folio/pipeline/diagram_extraction.py:1348-1361`, while correctly requiring new
injection seams in interaction and entity fallback helpers.

Fallback behavior is now explicit and compatible with graceful conversion: a
bad primary skips the LLM route, while a bad fallback is disabled and cannot be
called. The test plan is unusually good on cardinality and circuit breaking.
The remaining gaps are contract precision issues that would otherwise force an
implementer to invent public JSON and setup persistence behavior.

## 4. UX review

The run/skip/fail model, one warning per command, advisory-only suggestions,
and distinct truncation warning are coherent. Setup is appropriately secret-safe
and avoids a plaintext key option. Its omitted-option behavior must be frozen,
however, or two reasonable implementations could unexpectedly preserve,
replace, or detach a user's existing gateway/profile route.

## 5. Issues found

### Blocking (Critical)

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| P-1 | The architecture diagram routes `setup` into the command preflight service, whose prose contract includes source/local dependency checks, while §4.7 says setup performs an in-memory candidate model preflight. This can make setup incorrectly depend on Poppler/Office/PPTX readiness or cause two different services to be implemented. | `phase_a_spec.md:216-253`, `:330-352`, `:517-543` | direct-run | `nl -ba phase_a_spec.md | sed -n '216,253p;330,352p;517,543p'` shows the conflicting edge and prose responsibilities. | Draw setup directly to a provider-profile validation entry point (shared provider primitive, not command/source preflight), or explicitly define command preflight's setup mode and which checks are skipped. |

### Should-fix (Major)

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| P-2 | The inert env grammar and setup writer lack a round-trip contract for whitespace, `#`, quotes, backslashes, and `=` in values. Rejecting only newline/NUL does not tell the writer whether to quote or the reader whether characters are literal. | `phase_a_spec.md:169-174`, `:335-350` | static-inspection | Compare the parser rules with setup's accepted secret/base-URL inputs; no encoding rule is specified. | Define exact lexical rules (for example split once at `=`, exact name, remainder literal, full-line comments only, no trimming of values) and add setup-write → config-read sentinel tests. |
| P-3 | Setup option precedence and merge behavior are incomplete: the spec does not say whether CLI provider/model override an existing profile, what omitted `--base-url` does to an existing gateway, or whether a newly created named profile becomes the default route. | `phase_a_spec.md:335-346` | static-inspection | Enumerate existing/missing profile × supplied/omitted provider/model/base-url; several outcomes satisfy the current prose. | Add a precedence/merge table and table-driven tests, including preservation/removal of `base_url_env`, env assignments, and route selection. |
| P-4 | “All provider construction ... calls are forbidden for `skip` and `fail`” conflicts literally with model preflight, which must construct a client and issue retrieve/list calls before it can return model-unavailable `skip`. The intended boundary appears to be zero *downstream* calls after the decision. | `phase_a_spec.md:193-214`, `:240-250`, `:446-447` | static-inspection | Follow the model-unavailable path: retrieve/list occurs, then report becomes `skip`, contradicting an unqualified zero-construction rule. | State that bounded preflight calls are permitted; after the report is frozen, skip/fail permit zero new client construction and zero analysis/entity/fallback calls. Make tests distinguish preflight from downstream counts. |
| P-5 | The public JSON envelope is called stable, but “when relevant” leaves unclear whether inapplicable checks are omitted or emitted as `skip`, and the required/optional fields for messages, remediations, and suggestions are not defined. | `phase_a_spec.md:223-281` | static-inspection | Compare the 12-ID ordering table with the single-check JSON example; both sparse and full arrays satisfy the prose. | Freeze per-check presence rules and an exact record schema, then test full-array equality for no-source, single-source, mixed-batch, skip, and fail reports. |

#### Reachability gaps

The test strategy names end-to-end triggers for dependency, renderer, gateway,
credential, model, symlink, atomic-write, and provider-call suppression rules.
P-2 and P-3 identify the remaining cases whose triggering inputs cannot be
written precisely until their contracts are frozen.

### Minor

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| P-6 | The phrase “dated provider default” can be misread as a date-bearing model ID; the table is dated policy data, while Anthropic's selected ID is intentionally dateless and pinned. | `phase_a_spec.md:335-337` | static-inspection | Compare §4.7 with §4.1's pinned-ID explanation. | Say “default from the dated policy registry.” |

## 6. Positive observations

- The spec fixes the gateway/public-endpoint hazard without sacrificing default
  non-LLM conversion.
- Process-versus-env-file presence semantics are explicit and resolve each
  fallback independently.
- Provider lookup bounds, suggestion caps, prepared-client reuse, six-file
  batch cardinality, and zero downstream calls have concrete tests.
- Dynamic aliases cannot silently reuse stale cross-run cache entries.
- v1.5.2 truncation remains a distinct, well-protected regression contract.

## Verdict

Request changes

Resolve P-1 before implementation because the diagram currently assigns setup
to the wrong or incompletely defined readiness boundary. P-2 through P-5 should
be frozen in the same revision so Phase C does not invent persistence and
public JSON behavior. This is warning-only provider-limited evidence and does
not certify strict P3.

## 8. Notes

Reviewed branch `codex/folio-latest-model-policy-v1-6-0` at baseline
`e5232968123ee60ffaaeae891c350b0dc09b13ed` with the uncommitted Phase A artifact
present. No implementation tests were run because this is Phase B design
review. No strict-P3 or external-family claim is made.
