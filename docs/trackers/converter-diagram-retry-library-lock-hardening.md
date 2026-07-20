# converter-diagram-retry-library-lock-hardening — Tracker

| Phase | Owner | Status | Artifact | Evidence | Timestamp |
|-------|-------|--------|----------|----------|-----------|
| A (spec) | claude-opus | complete | docs/validation/converter-diagram-retry-library-lock-hardening/phase_a_spec.md | Problem, normative behavior, design, non-goals | 2026-07-19 |
| C (implementation) | claude-opus | complete | folio/converter.py + folio/cli.py + tests/test_diagram_retry.py | Lock (before sidecar emission) across sidecar + frontmatter + registry; re-read-inside-lock; byte-exact rollback + file-mode preservation; CLI contention clause; 15 regression tests | 2026-07-19 |
| D.2 (impl review) | claude-sonnet (isolated, provider-limited fallback) | complete | review-board/converter-diagram-retry-library-lock-hardening-D.2-claude-sonnet-adversarial.md | Round 1: no blockers found. Two maintainer rounds caught 7 real defects (r1: lock-before-sidecars, CRLF, temp-file, CLI; r2: file-mode regression + 2 doc fixes) — all fixed + regression-covered | 2026-07-19 |
| Field validation | claude-opus | complete | docs/validation/tier4_converter_diagram_retry_library_lock_hardening_*.md | Quartet (report/session_log/chat_log/prompt); full suite 2656 passed, 5 skipped (+15) | 2026-07-19 |
| E (retro) | claude-opus | complete | phase_e_retro.md | Shipped + limitations + follow-ups | 2026-07-19 |

Review mode: **provider-limited fallback** (external Codex/Gemini seats
route-blocked per `.llm-dev/routes.yaml`; strict P3 NOT certified; maintainer PR
review is the gate). See `external_provider_blockage.md`.
