---
id: folio-latest-model-policy-v1-6-0-B.2-codex-peer
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.2
role: peer
family: codex
evidence_labels_used:
  - static-inspection
status: completed
provider_limited_fallback: true
strict_p3_gap: "Tenant policy blocks external-family repository review; Codex is the authorized same-provider fallback."
canonical_p3_evidence: false
fallback_authorization_ref: "frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:460-488"
---

# Peer Review — folio-latest-model-policy-v1-6-0 / B.2 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:460-488`.
> Strict-P3 gap: `Tenant policy blocks external-family repository review; Codex is the authorized same-provider fallback.`
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Completeness check

Spec v1.3 closes the B.1 architecture blocker, every substantive B.1 contract
gap, and both minor B.2 follow-ups. Omitted-profile selection is deterministic,
and the test strategy now requires the setup-writer/config-loader/cohort
special-character round trip. No open Peer issue remains.

| Finding | Closure | v1.3 evidence |
|---|---|---|
| B.1 P-1 setup routed through command/source preflight | closed | §4.7 explicitly excludes command/source preflight and local dependencies (`phase_a_spec.md:365-368`); the diagram uses profile-only validation (`:618-621`). |
| B.1 P-2 env-file lexical and round-trip contract | closed | The parser splits once, treats the remainder literally, and specifies comments, whitespace, quotes, escapes, extra equals signs, and rejected bytes (`:171-182`); the composition test writes special-character values through setup and compares exact resolved bytes (`:474-481`). |
| B.1 P-3 setup precedence and merge behavior | closed | Profile selection has an explicit resolution order (`:370-374`), and the missing/existing/provider-change matrix freezes provider, model, gateway, route, and assignment preservation (`:376-401`). |
| B.1 P-4 preflight calls versus skipped downstream calls | closed | Bounded construction/retrieve/list is permitted while computing the report; the frozen skip/fail report forbids new clients and downstream calls (`:263-266`). Scope and state-machine wording use the same temporal boundary (`:64-68`, `:652-653`). |
| B.1 P-5 stable doctor JSON shape | closed | All 12 checks are always present and ordered; exact check/remediation fields, statuses, envelope keys, and representative-record status are frozen (`:231-287`). |
| B.1 P-6 “dated provider default” wording | closed | Setup selects the “default from the dated policy registry” (`:376-377`). |
| B.2 M-1 omitted `--profile` target | closed | Explicit name, valid routed primary, existing `default`, and new-config `default` precedence are deterministic; invalid route references remain errors (`:370-374`), with named test coverage (`:478-479`). |
| B.2 M-2 writer/loader/cohort sentinel | closed | The test writes spaces, `#`, quotes, backslashes, and extra equals signs through setup, reloads through config/cohort resolution, and compares exact bytes (`:479-481`). |

## 2. Diagram-prose cross-reference

| Diagram component | In prose? | Prose component | In diagrams? |
|---|---|---|---|
| Config and credential cohort resolver | yes | §4.2 | yes |
| Provider adapters and model policy | yes | §§4.1, 4.3 | yes |
| Doctor/convert/batch/ingest command preflight | yes | §§4.4–4.6 | yes |
| Setup profile-only validation | yes | §4.7 | yes |
| Setup atomic publisher | yes | §4.7 | yes |
| Converter and ingest pipelines | yes | §4.6 | yes |
| Fail/skip/run and truncation paths | yes | §§4.4, 4.6 | yes |

The former setup-to-command-preflight mismatch is gone. The state machine now
states §4.4's exact temporal boundary: bounded provider preflight may occur
before the report freezes, while the skip state performs no downstream
provider work.

## 3. Quality assessment

The v1.3 design is implementable without inventing architecture. Setup now
shares only provider-profile primitives with command preflight, while command
preflight remains responsible for source selection and local capabilities. The
credential parser, setup merge table, immutable report boundary, and exact JSON
record schema each assign one clear owner and deterministic behavior. Profile
selection and special-character persistence are now equally explicit.

Fallback semantics are especially strong. Primary unavailability yields a
graceful circuit breaker by default or a pre-output failure in strict mode;
unusable fallbacks are removed from the prepared route; bounded model lookup is
distinguished from post-decision analysis calls; and explicit gateway failures
cannot reach a public SDK default. Compatibility is also explicit for direct
library callers, legacy flat configuration, LLM-not-applicable formats, dynamic
aliases, and v1.5.2 truncation behavior. The added Git-index refusal also closes
the gap between “gitignored” and “safe from accidental commit” without mutating
the index on the user's behalf.

## 4. UX review

The public behavior is coherent: stable status words and JSON, one command-level
degradation warning, hidden secret input, advisory-only model suggestions, and
actionable setup recovery copy. Zero-option `folio setup llm` now predictably
targets the valid routed primary when one exists and otherwise falls back to the
named/new `default` profile. Invalid route references remain visible errors
rather than being silently repaired.

## 5. Issues found

### Blocking (Critical)

None.

### Should-fix (Major)

None.

### Minor

None. B.2 M-1 and M-2 are closed by `phase_a_spec.md:370-374` and
`:474-481`, respectively.

#### Reachability gaps

No unreachable validation rule was found. The source/dependency matrix, model
rejection, gateway failure, symlink and tracked-index refusal, publication
failure, special-character round trip, profile-selection matrix, and
run/skip/fail paths each have a named end-to-end test trigger.

## 6. Positive observations

- The amended setup diagram and prose now share one profile-only boundary and
  cannot accidentally require Poppler, Office, or extraction support.
- The exact env grammar and stable 12-check JSON schema remove implementation
  guesswork and preserve safe, deterministic machine output.
- Deterministic omitted-profile selection and the exact-byte sentinel test close
  both B.2 follow-ups without widening setup's mutation scope.
- The prepared-route circuit breaker cleanly separates allowed bounded preflight
  traffic from forbidden post-decision provider traffic.
- The test strategy covers batch probe cardinality, zero downstream analysis,
  fail-closed gateways, tracked/intent-to-add secret refusal, atomic secret
  publication, clean-wheel PPTX extraction, Python 3.10/3.13 CI, and all
  v1.5.2 truncation regressions.

## Verdict

Approve

The B.1 blocker and both B.2 minor follow-ups are closed. Spec v1.3 is complete,
internally aligned, and ready for implementation. This is warning-only
provider-limited evidence and does not certify strict P3.

## 8. Notes

Reviewed branch `codex/folio-latest-model-policy-v1-6-0` at
`e5232968123ee60ffaaeae891c350b0dc09b13ed`. This Phase B review used static
inspection only; no implementation tests were applicable. No strict-P3 or
external-family claim is made.
