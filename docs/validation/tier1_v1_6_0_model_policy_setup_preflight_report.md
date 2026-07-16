---
id: tier1_v1_6_0_model_policy_setup_preflight_report
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 model-policy, setup, and preflight validation report

**Run date:** 2026-07-15
**Branch:** `codex/folio-latest-model-policy-v1-6-0`
**Issue:** #82
**Release target:** v1.6.0
**Implementation gate:** **PASS FOR DRAFT PR**
**Strict lifecycle gate:** **WARNING / INCOMPLETE — provider-limited fallback is not strict P3**

## Answer-first result

The issue-82 implementation is ready for maintainer review in a draft PR. The
complete credential-free suite passes on Python 3.10, 3.13, and the local 3.14
environment with `2358 passed, 5 skipped` in each environment. A wheel built
from the worktree was installed with only the base package dependencies in a
clean environment; a real PPTX created there produced the expected text through
Folio. Focused security, setup, doctor, provider, conversion, ingest,
truncation, and packaging suites are green.

The release is not being merged or published by this run. Tenant policy blocked
the configured Anthropic, Google, and GLM review routes. The user authorized the
manifest's provider-limited exception, so same-provider reviews may support a
draft PR, but they remain warning-only and do not certify strict P3. Maintainer
review of the draft PR is the final human gate.

## Acceptance matrix

| Requirement | Result | Evidence |
|---|---|---|
| Base install includes PPTX extraction | PASS | `markitdown[pptx]>=0.1`; clean-wheel real-PPTX sentinel smoke passed. |
| Dated provider model policy | PASS | Central immutable registry; explicit IDs remain verbatim; retired/dynamic warnings are advisory. |
| Stable doctor interface | PASS | Fixed 12-check order, `pass|warn|fail|skip`, sanitized `1.0` envelope, source/directory/no-source tests. |
| Shared automatic preflight | PASS | One report per convert/batch/ingest run; six-file batch and renderer-retry cardinality covered. |
| Graceful non-LLM default | PASS | Skip suppresses downstream calls and writes visibly flagged degraded output. |
| Strict LLM mode | PASS | `--require-llm` exits 1 before output for applicable unusable routes. |
| Bounded model validation | PASS | Anthropic/OpenAI/Google lookup/list behavior is structured; suggestions are capped at three. |
| Explicit gateways fail closed | PASS | Missing/invalid configured gateway cohorts cannot reach SDK public defaults. |
| Safe interactive setup | PASS | Hidden input, no plaintext key option, symlink/index refusal, atomic ordered writes, mode `0600`, effective gitignore. |
| Profile-scoped env file | PASS | Only referenced names load; process credentials win as a complete profile cohort. |
| v1.5.2 truncation behavior | PASS | Single/chunk/reduce, parseable truncation rejection, escalation, fallback, exhaustion, and unavailable regressions remain green. |
| Required validation records | PASS | Report, chronological session log, chat-log platform exception, and prompt are present. |

## Test and build results

| Environment / layer | Command | Result |
|---|---|---|
| Python 3.14.6, complete suite | `./.venv/bin/python -m pytest tests/ -q` | PASS — 2358 passed, 5 skipped in 23.04s |
| Python 3.10.20, complete suite | `/private/tmp/folio-v160-py310-20260715/bin/python -m pytest tests/ -q` | PASS — 2358 passed, 5 skipped in 23.42s |
| Python 3.13.12, complete suite | `/private/tmp/folio-v160-py313-20260715/bin/python -m pytest tests/ -q` | PASS — 2358 passed, 5 skipped in 20.33s |
| Setup focused | setup/config suites | PASS — 54 setup tests after review corrections |
| Provider/preflight focused | provider/preflight suites | PASS — 129 passed, 2 skipped after review corrections |
| Converter/ingest focused | corrected prepared-route and ingest suites | PASS — 31 passed |
| Plain wheel install | `env PYTHON=./.venv/bin/python bash tests/validation/verify_v1_6_plain_install_pptx.sh` | PASS — `plain-install-pptx: PASS` |
| Whitespace | `git diff --check` | PASS |

No provider credential or live gateway was needed. The clean-wheel script
created its build, virtual environment, and PPTX under a temporary directory and
removed them on exit.

## Comparison with the v1.5.2 baseline

| v1.5.2 baseline | v1.6.0 validated state |
|---|---|
| 2188 passing tests, 6 skipped | 2358 passing tests, 5 skipped across three Python versions |
| Provider readiness surfaced as warning strings | Immutable structured preflight decision shared by CLI and runtime |
| Missing configured gateway could fall through to default endpoint | Explicit gateway cohort is validated and fails closed |
| API keys required manual environment setup | Hidden-input setup publishes an ignored mode-0600 `.folio.env` safely |
| PPTX MarkItDown support not guaranteed by base metadata | Base dependency carries the `pptx` extra and clean install is proven |
| Model identifiers scattered in defaults/docs | One dated policy registry owns provider defaults and warnings |

The test count increased by 170 passing cases while the v1.5.2 interaction
truncation scenarios remained part of the full regression suite.

## Defects found and corrected during validation

1. Two renderer tests attempted to use
   `/Users/jonathanoh/Documents/.folio_pdf_staging/test.pdf`, which is outside
   the managed workspace. Both now inject a temporary staging root.
2. The Tier-3 lifecycle test mocked downstream ingest analysis but did not
   isolate the newly automatic command preflight, so it wrote degraded content
   and failed the `[[Alice Chen]]` assertion. Its legacy mocked-LLM seam now
   explicitly bypasses command preflight.
3. The Python 3.10 packaging test imported `tomllib` unconditionally and failed
   collection with `ModuleNotFoundError: No module named 'tomllib'`. It now uses
   the project-supported `tomli` fallback.
4. Review identified missing direct tests for doctor copy, all-blank degraded
   conversion, and diagram fallback client reuse. Those regressions were added.
5. The first clean-wheel attempt reported `No module named build`; the build
   tool was installed in the workspace environment and the identical smoke
   then passed.
6. D.2 found that a generic exact-lookup failure plus absence from the first 20
   listed models was incorrectly called unavailable. It is now inconclusive
   unless the exact lookup reports an explicit HTTP 404.
7. D.2 found that dynamic-alias fallbacks did not disable primary-keyed cache
   reads, ingest omitted model-policy audit fields, an existing process-only
   gateway could not migrate through setup, and irrelevant local inspectors ran
   eagerly. All four paths now have direct passing regressions.
8. Production-shaped Google SDK probes found two release blockers: the real
   `FinishReason.MAX_TOKENS` enum was not recognized, and the real model Pager
   silently fetched later pages. Enum normalization and current-page-only Pager
   inspection now pass both real-SDK repros.
9. The first aggregate final gate found that the wheel validation script chose
   an unprepared system interpreter when `PYTHON` was omitted. It now defaults
   to the repository's prepared `.venv` interpreter, validates that selection,
   and preserves explicit interpreter overrides. The corrected clean-wheel
   check and the complete 20-gate matrix both pass.
10. The first draft-PR CI run exposed five Linux-only fixture failures: legacy
    tests mocked conversion but allowed the new command preflight to reject the
    runner's missing Office renderer first. Those tests now isolate the
    preflight boundary because their subjects are retry cadence and CLI output.
    All five pass on Python 3.10, 3.13, and 3.14, and the post-fix full local
    suite remains `2358 passed, 5 skipped`.

No acceptance criterion was weakened to make these checks pass.

## Scope, security, and cleanup

- Implementation and evidence paths are enumerated by the manifest.
- The manifest forbids `.env`, `.folio.env`, `tests/validation/.env`, build
  output, session logs outside the validation quartet, and credential literals.
- No live API key was used, written, logged, or committed.
- `.folio.env` and `tests/validation/.env` are absent at gate time.
- Public doctor records and setup results exclude live clients, credential
  values, credential fingerprints, and unsanitized configuration input.
- Setup refuses symlink destinations and tracked or intent-to-add secret files
  before requesting hidden input.

## Lifecycle evidence limitation

Design and implementation review artifacts are explicitly marked
`provider_limited_fallback: true` and `canonical_p3_evidence: false`. The
external-provider blockage is hash-bound in the lifecycle directory. The
provider-limited lifecycle verifier is expected to remain non-zero by design;
this is evidence honesty, not a code failure.

## Gate decision

**PASS for a draft PR to close #82 on merge.** The code, tests, packaging, and
credential-free validation satisfy the v1.6.0 implementation contract. The
final aggregate preflight reports `OK (20 passed)`.

**Do not merge, tag, publish v1.6.0, or close #82 from this run.** Jonathan Oh's
review of the draft PR is required. Strict P3 remains uncertified.
