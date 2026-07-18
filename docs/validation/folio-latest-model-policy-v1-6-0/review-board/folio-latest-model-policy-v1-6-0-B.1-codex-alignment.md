---
id: folio-latest-model-policy-v1-6-0-B.1-codex-alignment
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.1
role: alignment
family: codex
evidence_labels_used:
  - orchestrator-preflight
  - static-inspection
reference_documents_consulted:
  - docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md
  - docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal_review.md
  - docs/specs/v0.4.0_multi_provider_llm_support_spec.md
  - docs/product/02_Product_Requirements_Document.md
  - frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml
  - https://github.com/ohjonathan/folio.love/issues/82
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks the configured external reviewer families
canonical_p3_evidence: false
fallback_authorization_ref: user authorization on 2026-07-15 to use provider-limited-review-exception for this PR
status: completed
---

# Alignment Review — folio-latest-model-policy-v1-6-0 / B.1 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `user authorization on 2026-07-15 to use provider-limited-review-exception for this PR`.
> Strict-P3 gap: `tenant policy blocks the configured external reviewer families`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Architecture compliance

The spec preserves Folio's existing provider abstraction, profile routing,
graceful source-capture principle, frontmatter audit surface, and deterministic
DOCX/email paths. The new model-policy, credential-resolution, and command
preflight modules have distinct ownership and feed existing converter/ingest
orchestration rather than bypassing it. The process/env-file cohort extension
is consistent with the historical rule that configuration stores environment
names rather than secrets.

The explicit CLI-boundary enforcement is a documented compatibility choice:
public `convert`, `batch`, and `ingest` commands are preflighted once, while
standalone Python callers retain the historical process-environment API unless
they supply a report. That boundary should remain visible in README/API notes.

## 2. Diagram-architecture cross-reference

Both diagrams match §§4.1–4.8. Config/cohort resolution feeds adapters and the
preflight service; only a prepared route reaches converter/ingest; fail and skip
states prevent provider calls; setup publishes gitignore/config/env in the
declared order. External provider APIs and local extraction dependencies are
visually labeled. The state machine includes local fatal, optional skip, strict
fail, runtime truncation escalation, and completed output.

## 3. Roadmap alignment

The spec implements issue #82's exact user journey: catch PPTX dependencies and
renderer prerequisites before batch output, validate enterprise gateway models
once, show run/skip/fail state, and provide a hidden-input setup flow. It also
implements the approved two-release plan's v1.6.0 half while preserving the
already released v1.5.2 truncation contract. The task correctly ends at a draft
PR because the user requested review before merge.

## 4. Constraint verification

| Constraint | Source | Verified? | Evidence |
|---|---|---|---|
| Graceful non-LLM source capture is default | issue #82 desired outcome; proposal automatic preflight | yes | spec §§1, 4.4, 4.6 |
| Strict LLM availability is opt-in | approved plan; proposal | yes | spec §§2.1, 4.4–4.6 |
| Explicit model IDs are never substituted | approved plan; proposal | yes | spec §§2.1, 4.1, 6.4 |
| Explicit gateway configuration fails closed | approved plan; Pre-A review PR-T-2 | yes | spec §§1, 4.2–4.4 |
| Profile config stores env names, not secrets | v0.4.0 multi-provider spec §§3.3–3.5 | yes | spec §§4.2, 4.7 |
| Product seats required for both design rounds | manifest model assignments | planned | B.1 Product artifact is required alongside this review |
| Validation quartet per run | AGENTS.md user custom standard | yes | spec §4.8 and §6.3 |
| Contract enums have row-level anchors | Template 12 §11 | **no** | spec §11 groups all reason codes and all source rows instead of enumerating them |

## 5. Backward compatibility

The spec calls out provider-aware missing-model defaults, no rewriting of
explicit models, env-file opt-in, the intentional complete-cohort security
change, commented example gateway settings, CLI-boundary enforcement, and
package rollback. The provider preflight return type is correctly identified as
internal. The `.ppt` fidelity change is documented rather than presented as
native PPTX parity.

## 6. Consistency check

No conflict was found with the approved proposal after its gateway amendment.
The spec's `run|skip|fail` values, optional gateway skip, strict failure, and
zero-call rule match the Pre-A verdict. The curated provider defaults match the
dated resolution. The sole structural inconsistency is internal to the spec:
§11 does not meet the row-level enumeration contract it claims to follow.

## 7. Deviation report

| Divergence | Authority cited? | Authority source | Severity |
|---|---|---|---|
| Direct Python callers are not automatically preflighted unless given a report | yes | spec §§2.2, 7; compatibility boundary for the user-facing CLI contract | should-fix documentation note |
| §11 collapses 16 reason codes and six source rows into aggregate rows | no | Template 12 §11 requires every enum value as a row | blocking |

## 8. Issues found

### Blocking

| ID | Description | Authority violated | Artifact location | Evidence | Suggested action |
|---|---|---|---|---|---|
| A-1 | The contract checklist uses one `all 16 listed values` row and one `all six source rows` row. Template 12 requires every enum value from §§1–10 to have its own row and implementation anchor. Check IDs and reason codes are public machine-contract enums, so aggregate rows leave Phase C/D.2 audit gaps. | `.llm-dev/framework/templates/12-spec-author.md` §11 rules | `phase_a_spec.md` §11 | static-inspection | Expand §11 to one row for every check ID, reason code, and source type; keep exact implementation/test anchors. |

### Should-fix

| ID | Description | Authority | Artifact location | Evidence | Suggested action |
|---|---|---|---|---|---|
| A-S1 | The CLI-only automatic-preflight boundary is reasonable but easy to miss when issue #82 says a convert/batch/ingest run. | issue #82; user plan | spec §§2.2, 7 | static-inspection | State in §4.5 and README that automatic enforcement is the CLI contract; Python callers may pass a report explicitly. |

### Minor

None.

## Verdict

Request changes

The direction and compatibility posture align, but A-1 is a framework-blocking
spec-structure defect. Expand the row-level checklist, then re-run the full B.2
board. A-S1 can be closed in the same edit.

## 10. Notes

This review used static inspection and the manifest conformance result already
recorded by the orchestrator. It did not run implementation tests or contact a
provider. Findings are real, but this artifact remains warning-only and cannot
discharge strict-P3 alignment.
