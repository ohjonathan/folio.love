---
id: folio-latest-model-policy-v1-6-0-proposal-verdict
deliverable_id: folio-latest-model-policy-v1-6-0
phase: "-A.proposal"
role: proposal-reviewer
family: gpt
proposal_doc: docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md
evidence_labels_used:
  - orchestrator-preflight
  - static-inspection
status: completed
---

# Proposal Review — folio-latest-model-policy-v1-6-0

> **Historical review notice (2026-07-16):** The approved 2026-07-15 default
> table is retained below as evidence of the decision external falsification
> later corrected. Spec v1.4 and the consolidated PR #88 follow-up are the
> current model-policy and JSON-contract authority.

## 1. Context header

- **Proposal doc:** `docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md`
- **Date:** 2026-07-15
- **Reviewer family:** gpt
- **Author family (excluded from this review):** codex
- **Overall verdict:** Proceed to Phase A
- **Evidence caveat:** This is an authorized same-provider, warning-only fallback review. It does not demonstrate external-provider diversity or certify strict P3; maintainer review of the draft PR remains required.

## 2. Feasibility

The proposal can become a deliverable in one reasonable spec pass. Its breadth is justified by a single safety boundary: setup produces the selected credential/model route, preflight decides whether that route may execute, and every downstream LLM stage must consume the same command-scoped decision. Existing extraction, routing, degraded-ingest, metadata, and cache seams provide credible integration points. Phase A must freeze the detailed schemas, provider bounds, setup publication recovery, and cache rules before implementation, but no missing capability, resource, or authority blocks specification. The orchestrator preflight recorded a valid manifest, scope gate, and supported Python test matrix; external-family review remains policy-blocked and is not represented as satisfied.

## 3. Lens findings

### 3.1 Product-lens findings (adversarial posture)

| ID | Description | Location | Evidence | Disagreement with Technical lens? |
|----|-------------|----------|----------|------------------------------------|
| PR-P-1 | One shared readiness decision directly addresses the operator problem: failures are found before output, while optional LLM loss still yields visibly degraded source capture. | proposal §§ Recommendation, One readiness decision per command, Automatic preflight | static-inspection | no |
| PR-P-2 | Keeping `latest` opt-in and preserving explicit IDs avoids invisible behavior changes while still giving setup useful current defaults. | proposal § Options considered | static-inspection | no |
| PR-P-3 | The release is large, but splitting setup, gateway cohorts, doctor, and execution preflight would expose inconsistent intermediate behavior. The non-goals keep adjacent OCR, renderer redesign, keychains, and unrelated commands out of scope. | proposal §§ Recommendation, Explicit non-goals | static-inspection | yes |
| PR-P-4 | Legacy `.ppt` should not be marketed as PPTX-equivalent. v1.6.0 should use renderer-normalized PDF followed by `pdfplumber` text extraction and explicitly warn that binary-PPT text fidelity may be lower than native PPTX extraction. | proposal §§ Source and dependency applicability, Open questions | static-inspection | no |

### 3.2 Technical-lens findings (alignment posture)

| ID | Description | Location | Evidence | Disagreement with Product lens? |
|----|-------------|----------|----------|----------------------------------|
| PR-T-1 | The shared immutable preflight result aligns with current provider, converter, ingest, metadata, and cache boundaries and supplies the required command-wide circuit breaker. | proposal §§ Problem and evidence, One readiness decision per command | static-inspection | no |
| PR-T-2 | The amended gateway rule is sound: missing or invalid explicit gateway configuration selects `llm_mode: skip` with zero provider/public-endpoint calls in default mode and `llm_mode: fail` under `--require-llm`. Local dependency or globally unparseable configuration remains fatal. | proposal §§ `folio doctor`, Automatic preflight, Env-file credential cohorts | static-inspection | no |
| PR-T-3 | The process-versus-env-file cohort rule prevents enterprise credentials and gateway URLs from being mixed across sources; independent fallback resolution preserves existing route semantics without weakening fail-closed behavior. | proposal § Env-file credential cohorts | static-inspection | no |
| PR-T-4 | The exact curated setup defaults are approved as dated policy data for 2026-07-15: Anthropic `claude-sonnet-4-6`, OpenAI `gpt-5.6-terra`, and Google `gemini-3.5-flash`. They are defaults only; explicit configured IDs remain verbatim and are never substituted. | proposal §§ Options considered, Open questions; manifest § references | orchestrator-preflight | no |
| PR-T-5 | Dynamic-alias cache reuse and multi-file setup publication are correctly identified as cross-cutting risks, but Phase A must state deterministic cache identity and recovery/rollback contracts. | proposal §§ Output and cache auditability, Risks and mitigations | static-inspection | no |
| PR-T-6 | Packaging closure is testable: the manifest requires the PPTX extra plus a clean-wheel real-PPTX extraction gate, while the source matrix keeps renderer and Poppler requirements distinct from text extraction. | proposal §§ Acceptance outline, Source and dependency applicability; manifest § gate prerequisites | orchestrator-preflight | no |

### 3.3 Product-vs-Technical disagreements (high-signal)

| Product lens says | Technical lens says | Resolution required before A? |
|---|---|---|
| A single release is easier to understand but carries broad surface area. | The surfaces share one authorization and audit boundary; separate releases could make doctor disagree with execution or permit unsafe gateway fallback. | No. Keep one release and require Phase A to enumerate modular contracts and ownership boundaries. |
| Operators need graceful default conversion even when LLM setup is unusable. | Explicit gateway failure must never construct a public or provider client. | No. The amended `run\|skip\|fail` decision resolves this: default mode degrades with `skip`; strict mode fails; both suppress provider calls. |
| Users may expect `.ppt` and `.pptx` to have equal text fidelity. | MarkItDown's PPTX extra does not establish native binary-PPT extraction parity. | No. Promise normalized-PDF/`pdfplumber` fallback for `.ppt` and document the fidelity limitation. |

## 4. Scope sanity

The proposal is appropriately sized as one v1.6.0 reliability deliverable because its components share a security-critical state transition from configuration to authorized execution. It should not split. Phase A should preserve the explicit exclusions and organize the implementation into model-policy, credential-resolution, preflight, setup, and rendering adapters so the unified release does not become a monolith.

## 5. Reviewer diversity check

This session covered both required pre-A lenses. The reviewer family is `gpt`; the proposal author family is `codex`, so the same-family halt condition does not apply. Both sessions are nevertheless on the same provider under the user-authorized provider-limited exception. This artifact is warning-only fallback evidence, claims no external-provider diversity, and does not certify strict P3.

## 6. Unknowns worth resolving before Phase A

### Resolved `must-resolve-pre-A`

1. **Provider defaults:** approve the 2026-07-15 curated table: Anthropic `claude-sonnet-4-6`, OpenAI `gpt-5.6-terra`, Google `gemini-3.5-flash`.
2. **Legacy `.ppt`:** require renderer normalization to PDF, then `pdfplumber` text extraction, with an explicit reduced-fidelity limitation relative to native PPTX extraction.
3. **Gateway and JSON decision:** use `llm_mode: run\|skip\|fail`; missing/invalid explicit gateway state degrades with `skip` by default and fails only under `--require-llm`, while always suppressing all provider/public-endpoint calls.

### `resolve-during-A`

1. Freeze check IDs, reason codes, ordering, exit statuses, and mixed-source `ready`/`llm_mode` rules.
2. Freeze bounded provider lookup/list timeouts, page sizes, retry limits, and custom-gateway lookup-unsupported behavior.
3. Define setup merge behavior, lazy/raw config discovery, symlink boundaries, atomic multi-file publication order, and recovery after a later replace fails.
4. Define env-file grammar and exact process/env-file presence, empty-value, and fallback-cohort semantics.
5. Define the model-policy schema/version, dynamic-alias cache identity, and configured-versus-observed model metadata.
6. Enumerate degraded-output review flags and prove zero downstream calls for every skipped route.

### `defer`

Automatic model migration, provider-neutral `latest`, remote policy refresh, keychain integrations, multiple/interpolated env files, OCR, renderer redesign, and readiness expansion to unrelated commands remain deferred as proposed.

## 7. Verdict

**Proceed to Phase A.** PR-P-1 and PR-T-1 establish strong problem-solution and architecture fit; PR-P-3 supports the single-release boundary despite its breadth; PR-T-2 and PR-T-3 close the gateway and credential-cohort safety concern; and PR-T-4 plus PR-P-4 resolve both original must-resolve questions. The remaining items in §6 are contract details suitable for Phase A, not reasons to revise or split the direction.

## 8. Notes

Round 1. Review used static inspection of the amended proposal and manifest/tracker evidence recorded by orchestrator preflight. No live provider call, implementation test, external-family review, or strict-P3 certification is claimed.
