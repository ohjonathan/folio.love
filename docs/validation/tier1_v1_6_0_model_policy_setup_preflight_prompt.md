# Tier 1 Validation Prompt — Folio v1.6.0 model policy, setup, and preflight

Validate the implementation of issue #82 and the approved
`folio-latest-model-policy-v1-6-0` spec v1.3 before opening a draft PR.

Required evidence:

1. Focused tests cover model policy, literal env-file parsing and complete
   credential cohorts, fail-closed gateways, bounded provider lookup and model
   suggestions, the fixed doctor JSON envelope, source/dependency/renderer
   matrices, setup secret safety and atomic writes, CLI preflight reuse, zero
   downstream calls after rejection, and degraded/strict conversion and ingest.
2. Existing v1.5.2 single/chunk/reduce truncation, retry, fallback, exhaustion,
   `analysis_truncated`, and unavailable-path tests remain green.
3. The complete credential-free test suite passes.
4. A wheel is built and installed in a clean virtual environment outside the
   repository. A real PPTX created after the plain base install yields the
   expected text through Folio.
5. Package metadata is `1.6.0` with `markitdown[pptx]>=0.1` in base
   dependencies; Python 3.10 and 3.13 remain in CI.
6. Manifest conformance, authoring constraints, changed-path scope, forbidden
   symbols, secret scans, and whitespace checks pass. Lifecycle verification
   must honestly remain provider-limited/incomplete because tenant policy
   prevented real external-family receipts.
7. No API key or temporary live credential is created or committed. If a live
   probe becomes necessary, use only ignored `tests/validation/.env` and delete
   it immediately.

Produce the mandatory report, chronological session log, chat-log platform
exception/decision record, and this prompt under `docs/validation/`. The gate
decision may recommend only a draft PR for maintainer review; do not merge,
tag, publish, or close issue #82.
