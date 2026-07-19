# Tier-1 Session Log — Folio v1.7.0 document graph operations

Chronological record of the orchestrated implementation run (2026-07-18).
Commands shown with observed results. Live provider calls: 0.

## Phase 0 — Preflight & isolation

- `ontos activate` → `usable_with_warnings` (473 pre-existing enum/orphan
  warnings, unrelated); loaded PRD, ontology architecture, roadmap, graphify
  lessons.
- `scripts/llm-dev doctor` → FAIL (framework checkout missing).
- `git submodule update --init .llm-dev/framework` → checked out `94f7a0b`
  (exit 0); re-ran `scripts/llm-dev doctor` → **PASS** (worker CLIs claude,
  codex, gemini present; glm absent).
- Confirmed PRs #89/#90/#91/#93 merged (all docs-only; graph ops greenfield).
- `git fetch origin`; `git switch -c feature/folio-document-graph-operations-v1-7-0 origin/main`;
  base SHA `965b26a`; working tree clean → no worktree isolation needed.
- Baseline `pytest tests/test_graph.py tests/test_graph_cli.py` → 51 passed.

## Phase 1 — Lifecycle contract

- `scripts/llm-dev new folio-document-graph-operations-v1-7-0` scaffolded the
  currency-converter demo manifest + tracker; replaced with the normative
  contract (`manifest_version 1.14.0`, `user_facing true`, spec-first).
- Authored spec, implementation prompt, tracker, pre-A proposal + review,
  `external_provider_blockage.md` (sha256 `e4f3e713…`, wired into the manifest).
- `scripts/llm-dev verify …` → after fixing `blockage_category` (→`provider_policy`),
  the real blockage sha256, and a `self_review_caveats` entry: **PASSED 4/4**.
- `scripts/llm-dev review-seats --check …` → exit 0 (18 sessions planned).

## Phase 2 — Design review (A / B.1 / B.3 / B.2)

- Spec v1.0 authored (docs/specs + phase_a_spec).
- B.1 four-lens independent review (isolated Claude-family sessions): all four
  "Request changes" with convergent findings (candidate sort key, alternate-path
  count semantics, supersedes-cycle normalization, cross-client status leak,
  exclusion-reason precedence, depth unit, canonical_graph_invalid trigger).
- Consolidated into spec **v1.1 §13**; B.2 re-review → Approve; B.3 canonical
  verdict → approve_for_implementation, no preserved blockers.

## Phase 3 — Implementation

- Added `folio/graph_scope.py`, `folio/graph_projection.py`,
  `folio/graph_queries.py`; `supersedes_cycle` block in `folio/graph.py`; three
  `@graph.command` subcommands in `folio/cli.py`; version → 1.7.0 in
  `folio/__init__.py` + `pyproject.toml`.
- Smoke-validated all 14 gold scenarios against a scratch corpus before writing
  formal tests (all matched the oracle, incl. GT-AFF-02 hub/hidden and
  GT-XCUT-02 cross-client redaction).

## Phase 4 — Tests

- Added `tests/graph_fixtures.py` (gold corpus from the frozen oracle),
  `tests/test_graph_queries.py` (14 GT scenarios + contract tests),
  `tests/test_graph_queries_unit.py` (projection/scope/algorithm units).
- Updated `tests/test_packaging.py` → 1.7.0.
- `pytest tests/test_graph_queries.py` → 24 passed (after threading
  `out_of_scope_endpoints` into the error envelope).
- `pytest tests/test_graph_queries_unit.py` → 15 passed.
- `pytest tests/` (full) → **2477 passed, 5 skipped**.

## Phase 5 — Implementation review (D.1–D.6)

- D.2 four-lens independent review of the runnable diff surfaced **four genuine
  blockers** the 14 gold scenarios miss:
  1. digest endpoint wrongly filtered as transit;
  2. client/engagement not frontmatter-authoritative (stale-registry cross-client
     leak);
  3. `affected` aggregation double-count;
  4. corrupt registry row → TypeError instead of structured error.
- D.4 fixes applied + 4 regression tests added; should-fixes (explain exclusion
  dedup/pre-truncation, human footer emitted count, override-flag help text,
  human cycle disclosure) also fixed.
- `pytest` focused graph suite → 94 passed; `pytest tests/` (full) →
  **2481 passed, 5 skipped**.
- D.1/D.3/D.4/D.5/D.6 + retro authored; D.5 three verifier sessions confirmed the
  fixes; D.6 → approve_draft_pr_only.

## Phase 6 — Docs & validation

- CHANGELOG `## [v1.7.0]` section; README `### folio graph` section; CLI help.
- Build measurements captured (22 docs / 35 edges / ~4.8 ms / ~95 KiB).
- Validation quartet authored.
- `ontos map --sync-agents`; `ontos doctor` (see report).

## Phase 7 — Git & draft PR

- Staged intended files; committed with phase-appropriate messages; normal
  `git push`; opened one draft PR against `main` linking PR #89 and Issue #92.
- (See report/final summary for the commit SHA, PR URL, and gate outputs.)

## Post-D.6 corrective pass (maintainer review of PR #94)

- Confirmed the working checkout: the request named an OneDrive path that is a
  different repo (`stanza-prequel`); the authoritative branch/HEAD/PR
  (`feature/...`, `e64abcb`, folio.love #94) resolve to
  `/Users/Jonathan_Oh/Developer/folio.love`, so the pass ran there. The OneDrive
  path was not modified.
- Fix 1 (hub-threshold): `_enumerate_paths` gained `no_expand_hubs` (path,
  forward out-degree) and `no_enter_hubs` (affected, reverse hubs); `path`
  computes/enforces/discloses hubs; `affected` representative/alternate share the
  hub-suppressed reachable graph.
- Fix 2 (`registry_corrupt`): `_prepare` returns `registry_corrupt` for missing
  and malformed `registry.json`.
- Fix 3 (`affected.alternate_path_count`): same-min-length only.
- Added 13 regression tests. `pytest` focused graph suite → **108 passed**;
  `pytest tests/` → **2494 passed, 5 skipped**; `git diff --check` exit 0;
  `scripts/llm-dev verify` 4/4; `review-seats --check` exit 0;
  `gate-preflight --all` 18/18; `verify-lifecycle --mode provider-limited-fallback`
  status `provider_limited_fallback_incomplete` (unchanged, disclosed).
- Committed on the same branch (no history rewrite) and pushed with normal
  `git push` (guard allowed; private repo). PR #94 kept draft; Issue #92 open.

## Notes on evidence honesty

External-provider review diversity was harness-blocked (route profile forbids
cross-provider transmission; glm absent); all review/verify lenses ran on the
author's Claude family in isolated sessions. Strict P3 is not certified;
`verify-lifecycle --mode provider-limited-fallback` reports the run as
provider-limited INCOMPLETE by design (matching the v1.6.0 precedent).
