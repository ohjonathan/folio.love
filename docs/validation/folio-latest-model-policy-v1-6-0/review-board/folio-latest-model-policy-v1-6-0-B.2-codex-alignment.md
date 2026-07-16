---
id: folio-latest-model-policy-v1-6-0-B.2-codex-alignment
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.2
role: alignment
family: codex
evidence_labels_used:
  - orchestrator-preflight
  - static-inspection
reference_documents_consulted:
  - docs/validation/folio-latest-model-policy-v1-6-0/phase_a_spec.md
  - docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md
  - docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal_review.md
  - docs/validation/folio-latest-model-policy-v1-6-0/review-board/folio-latest-model-policy-v1-6-0-B.1-codex-alignment.md
  - docs/specs/v0.4.0_multi_provider_llm_support_spec.md
  - frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks the configured external reviewer families
canonical_p3_evidence: false
fallback_authorization_ref: user authorization on 2026-07-15 to use provider-limited-review-exception for this PR
status: completed
---

# Alignment Review — folio-latest-model-policy-v1-6-0 / B.2 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per user authorization on
> 2026-07-15. This artifact is not external-family evidence and does not certify
> strict-P3 closure.

## 1. Architecture compliance

Spec v1.3 keeps configuration, credential cohorts, provider adapters, model
policy, command preflight, conversion, ingest, and setup publication as separate
components. The amended diagram now routes `setup llm` through profile-only
validation instead of document/source preflight, so setup cannot accidentally
require Poppler, an Office renderer, or an extractor.

## 2. Diagram-architecture cross-reference

The architecture diagram and state machine agree with §§4.1–4.8. Command
preflight owns source/local checks for doctor/convert/batch/ingest; profile-only
validation owns setup; and only a frozen `run` route reaches provider-bearing
pipeline stages. The fail, skip, degraded-output, runtime-truncation, and
setup-publication flows are represented.

## 3. Roadmap alignment

The spec implements issue #82 and the approved v1.6.0 plan without expanding
the task into merge, release, or issue closure. It preserves v1.5.2 truncation
behavior, explicit model IDs, graceful source capture, opt-in strict LLM mode,
and fail-closed enterprise routing.

## 4. Constraint verification

| Constraint | Source | Verified? | Evidence |
|---|---|---|---|
| Graceful source capture is default | issue #82; approved plan | yes | §§1, 4.4–4.6 |
| Strict LLM availability is opt-in | approved plan | yes | §§2.1, 4.4–4.6 |
| Explicit model IDs are never substituted | approved plan | yes | §§2.1, 4.1, 6.4 |
| Explicit gateways fail closed | approved plan; Pre-A | yes | §§1, 4.2–4.4 |
| Setup excludes source/local dependency checks | B.1 P-1 | yes | §§4.7, 10.1 |
| CLI-only automatic-preflight boundary is explicit | B.1 A-S1 | yes | §§2.2, 4.5, 7 |
| Every public contract enum has a row-level anchor | Template 12 §11; B.1 A-1 | yes | §11 lists every check ID, all 17 reason codes, and all six source rows |
| Tracked secret destinations are refused before prompting | B.2 X-2-1 | yes | §4.7 index-entry refusal, including intent-to-add |
| Setup omitted-profile behavior is deterministic | B.2 peer minor | yes | §4.7 profile-selection order |
| JSON examples and call-count boundaries are unambiguous | B.2 X-2-2/X-2-3 | yes | §§2.1, 4.4, 10.2 |
| Validation quartet is mandatory | AGENTS.md | yes | §§4.8, 6.3 |

## 5. Backward compatibility

Existing process-only profiles and direct Python callers retain their stated
compatibility path. The complete-cohort rule is explicitly identified as an
intentional security correction. Explicit configured model IDs are not
rewritten, and rollback guidance does not weaken gateway validation.

## 6. Consistency check

The machine envelope, human status words, setup merge table, literal env-file
grammar, tracked-destination refusal, and effective gitignore requirement are
internally consistent. The spec distinguishes bounded provider calls used to
compute preflight from the zero downstream calls required after a skip/fail
decision is frozen, and labels its JSON check record as an excerpt from the
mandatory twelve-record array.

## 7. Deviation report

| Divergence | Authority cited? | Authority source | Severity |
|---|---|---|---|
| Direct Python callers are not automatically preflighted | yes | §§2.2, 4.5, 7 compatibility boundary | accepted |
| Same-provider review is used because external families are tenant-blocked | yes | manifest exception and user authorization | warning-only evidence gap |

## 8. Issues found

### Blocking

None.

### Should-fix

None.

### Minor

None.

## Verdict

Approve

The B.1 alignment blocker and documentation note are closed. The design is
implementation-ready under the authorized provider-limited exception, with
maintainer review of the draft PR retained as the final human gate.

## 10. Notes

This review is based on static inspection and the passing manifest/authoring
checks. It does not contact providers, certify external-family diversity, or
claim strict-P3 closure.
