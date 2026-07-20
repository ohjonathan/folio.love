# folio-relation-capture-operations — Tracker

| Phase | Owner | Status | Artifact | Evidence | Timestamp |
|-------|-------|--------|----------|----------|-----------|
| -A.proposal | claude-sonnet (fallback: claude-opus) | complete | docs/validation/folio-relation-capture-operations/pre_a_proposal_review.md | product-owner authorization recorded | 2026-07-19 |
| A (spec) | claude-opus | in_progress | docs/specs/folio_relation_capture_operations_spec.md | — | 2026-07-19 |
| B.1 (design review) | peer/alignment/adversarial/product | pending | review-board/ | — | — |
| B.3 (design consolidation) | claude-opus | pending | _B.3_canonical_verdict.md | — | — |
| C (implementation) | claude-opus | pending | folio/*.py + tests/ | — | — |
| D.1 (impl peer) | claude-opus | pending | review-board/ | — | — |
| D.2 (impl review) | peer/alignment/adversarial/product | pending | review-board/ | — | — |
| D.3 (impl consolidation) | claude-opus | pending | _D.3_canonical_verdict.md | — | — |
| D.4 (fixes) | claude-opus | pending | d4_fix_summary.md | — | — |
| D.5 (verification) | 3 verifier families | pending | review-board/ | — | — |
| D.6 (final approval) | claude-opus | pending | d6_final_approval.md | — | — |
| Field validation | claude-opus | pending | docs/validation/tier4_relation_capture_field_validation_*.md | — | — |
| E (retro) | claude-opus | complete | phase_e_retro.md | — | 2026-07-19 |
| D.4b (corrective pass PR #97) | claude-opus | complete | corrective_pass_pr97.md | 5 blocking defects fixed + regression-guarded; full suite 2634 passed | 2026-07-19 |
| Follow-up: converter diagram-retry lock hardening | claude-opus | complete | frameworks/manifests/converter-diagram-retry-library-lock-hardening.yaml | Phase-E follow-up closed: sidecar emission + frontmatter + registry serialized on the library lock (acquired before emission), re-read inside the lock, byte-exact body incl. CRLF, operation-owned unique temps, byte-exact rollback, file-mode preservation, operator-visible contention; 15 deterministic regression tests | 2026-07-19 |

Review mode: **provider-limited fallback** (external Codex/Gemini seats
route-blocked per `.llm-dev/routes.yaml`; strict P3 NOT certified; maintainer PR
review is the gate). See `external_provider_blockage.md`.
