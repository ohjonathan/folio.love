---
id: tier1_v1_6_0_model_policy_setup_preflight_session_log
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 validation session log

**Run date:** 2026-07-15
**Operator:** Codex desktop task, supervised by Jonathan Oh
**Workspace:** `/Users/jonathanoh/Developer/folio.love`
**Branch:** `codex/folio-latest-model-policy-v1-6-0`
**Status:** implementation validation complete; draft-PR handoff only

## Recording policy

This log records the validation journey, including non-zero attempts. Commands
are shown as executed; output is preserved verbatim where it affects the gate.
The raw conversation cannot be exported by the desktop platform, so the paired
chat-log artifact records that limitation and the decision trail.

## Chronological actions

| Seq. | Command or action | Exit | Result / exact error |
|---:|---|---:|---|
| 1 | `ontos activate` | 0 | Activation completed as usable with warnings; Tier-1 map and task-critical docs were read directly. |
| 2 | `scripts/llm-dev doctor` | 0 | Repository-local framework was activated before planning. |
| 3 | Expanded and validated `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml` | N/A | Scope combined model policy, doctor/setup, automatic preflight, gateway cohorts, and PPTX packaging; contract stayed at manifest 1.14.0 because the v2 adopter D.4 fixture resolves against the framework checkout. |
| 4 | `scripts/llm-dev verify frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml` | 0 | Pre-implementation authoring checks passed 4/4. |
| 5 | Authored Pre-A, Phase A v1.3, B.1/B.2 reviews, and B.3 verdict | N/A | Spec-first gate approved implementation; all same-provider reviews were labeled warning-only. |
| 6 | Focused config/provider validation | 0 | 195 passed, 2 skipped. |
| 7 | Focused setup validation | 0 | 53 passed. Combined setup/config validation: 132 passed. |
| 8 | Focused preflight validation | 0 | 24 focused tests; 124 integration tests; 326 broader related tests passed. |
| 9 | `./.venv/bin/python -m pytest tests/ -q` | 1 | Three failures: two `PermissionError` writes to `/Users/jonathanoh/Documents/.folio_pdf_staging/test.pdf`, plus `AssertionError: Entity resolution should have produced wikilinks for confirmed entities` in `TestTier3Lifecycle.test_full_lifecycle`. |
| 10 | Patched the two renderer fixtures to replace `folio.pipeline.normalize._PPT_STAGING` with a `tmp_path` location | N/A | Production sandbox behavior was unchanged; tests no longer write outside the workspace. |
| 11 | Patched the Tier-3 mocked LLM fixture to return `None` from `folio.cli._run_command_preflight` | N/A | Preserved its legacy mocked-analysis purpose while production CLI preflight remains fully tested elsewhere. |
| 12 | `./.venv/bin/python -m pytest tests/ -q` | 0 | 2353 passed, 5 skipped in 23.54s on Python 3.14.6. |
| 13 | `env PYTHON=./.venv/bin/python bash tests/validation/verify_v1_6_plain_install_pptx.sh` | 1 | Exact failure: `/Users/jonathanoh/Developer/folio.love/.venv/bin/python: No module named build`. |
| 14 | `uv pip install --python .venv/bin/python build` | 0 | Approved dependency installation added the local build tool. |
| 15 | `env PYTHON=./.venv/bin/python bash tests/validation/verify_v1_6_plain_install_pptx.sh` | 0 | Built and installed `folio-love==1.6.0`; output ended with `plain-install-pptx: PASS`. Temporary tree was removed by the script trap. |
| 16 | `uv python install 3.10 3.13` | 0 | Installed Python 3.10.20 and 3.13.12 for the required compatibility matrix. |
| 17 | Created `/private/tmp/folio-v160-py310-20260715` and `/private/tmp/folio-v160-py313-20260715`; installed `.[dev]` into each | 0 | Both isolated test environments resolved successfully. |
| 18 | `/private/tmp/folio-v160-py310-20260715/bin/python -m pytest tests/ -q` | 2 | Collection stopped at `tests/test_packaging.py` with `ModuleNotFoundError: No module named 'tomllib'`. |
| 19 | Added the Python 3.10 `tomli as tomllib` fallback in `tests/test_packaging.py` | N/A | Test-only compatibility fix; package runtime metadata unchanged. |
| 20 | `/private/tmp/folio-v160-py310-20260715/bin/python -m pytest tests/ -q` | 0 | 2353 passed, 5 skipped in 30.35s. |
| 21 | `/private/tmp/folio-v160-py313-20260715/bin/python -m pytest tests/ -q` | 0 | 2353 passed, 5 skipped in 29.69s. |
| 22 | Added exact doctor, strict/degraded, all-blank, six-file batch, normalized legacy-PPT, and diagram-fallback reuse regressions | N/A | Runtime audit gaps were converted into direct tests; related focused suites passed. |
| 23 | `git diff --check` | 0 | No whitespace errors. |
| 24 | Confirmed `.folio.env` and `tests/validation/.env` are absent | 0 | No live provider credential was used or left behind. |
| 25 | `scripts/llm-dev gate-preflight frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml --category scope` | 1 | Exact terminal error: `llm-dev: gate-preflight halted: forbidden-symbol match on runtime surfaces`; synthetic `API_KEY=` parser records in `tests/test_config.py` were reported. |
| 26 | Renamed generic parser fixtures to `SELECTED_TOKEN`/`SELECTED_GATEWAY` and added a narrow manifest exemption for `tests/test_cli_setup.py` provider-name publication assertions | N/A | No secret or runtime surface was exempted; setup fixtures retain fixed non-credential sentinels. |
| 27 | Re-ran the scope gate | 0 | Forbidden-symbol scan passed with declared test/manifest suppressions; changed-path and secret checks passed 2/2. |
| 28 | D.2 peer, alignment, and adversarial reviews | N/A | Initial verdicts were Request Changes. Findings covered bounded-list certainty, dynamic fallback caching, ingest policy metadata, process-only gateway migration, irrelevant inspectors, Google finish-reason enum handling, and Google Pager auto-pagination. |
| 29 | Implemented D.4 corrections and five new direct regressions | N/A | No acceptance criterion was weakened; Product behavior and strict-P3 caveat were unchanged. |
| 30 | `./.venv/bin/python -m pytest tests/test_llm_providers.py tests/test_preflight.py -q` | 0 | 129 passed, 2 skipped in 12.03s. |
| 31 | `./.venv/bin/python -m pytest tests/test_converter_integration.py::TestCommandPreflightEnforcement::test_run_reuses_frozen_clients_across_all_llm_stages tests/test_ingest_integration.py -q` | 0 | 31 passed in 0.35s. |
| 32 | `./.venv/bin/python -m pytest tests/test_cli_setup.py -q && ./.venv/bin/python -m compileall -q folio` | 0 | 54 passed in 0.70s; module compilation passed. |
| 33 | `./.venv/bin/python -m pytest tests/ -q` | 0 | Final post-review local result: 2358 passed, 5 skipped in 23.04s on Python 3.14.6. |
| 34 | `/private/tmp/folio-v160-py310-20260715/bin/python -m pytest tests/ -q` | 0 | Final post-review result: 2358 passed, 5 skipped in 23.42s on Python 3.10.20. |
| 35 | `/private/tmp/folio-v160-py313-20260715/bin/python -m pytest tests/ -q` | 0 | Final post-review result: 2358 passed, 5 skipped in 20.33s on Python 3.13.12. |
| 36 | Post-fix D.2 re-review with real `google-genai` enum and Pager shapes | 0 | Peer, alignment, and adversarial verdicts changed to Approve; enum returned `truncated=True`, Pager made zero hidden next-page calls, and all other closure repros passed. |
| 37 | `env PYTHON=./.venv/bin/python bash tests/validation/verify_v1_6_plain_install_pptx.sh` | 1 | Final sandboxed rerun could not resolve the isolated `wheel` build dependency: `ERROR: Could not find a version that satisfies the requirement wheel` and `ERROR: No matching distribution found for wheel`. |
| 38 | Same command with approved network access | 0 | Final corrected-tree wheel built, plain base dependencies installed, and output ended with `plain-install-pptx: PASS`; the temporary tree was removed. |
| 39 | `git commit -m "feat: add v1.6 model policy setup and preflight"` | 0 | Created commit `659aad8` for the first final-gate attempt. |
| 40 | `scripts/llm-dev gate-preflight frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml --all` | 1 | Nineteen gates passed. `G-test-wheel-pptx` failed because the validation script defaulted to the system interpreter, which reported `/opt/homebrew/opt/python@3.14/bin/python3.14: No module named build.__main__; 'build' is a package and cannot be directly executed`. |
| 41 | Changed the wheel validation script's default interpreter to the checked project `.venv` interpreter and added an executable precondition | N/A | This removes host-interpreter ambiguity while preserving explicit `PYTHON=...` overrides. |
| 42 | `bash tests/validation/verify_v1_6_plain_install_pptx.sh` with approved network access | 0 | The corrected script built and installed the wheel in a fresh environment and printed `plain-install-pptx: PASS`. |
| 43 | `scripts/llm-dev gate-preflight frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml --all` with approved network access | 0 | Final result: all 20 cardinality and gate-prerequisite checks passed, including the full suite and clean-wheel PPTX extraction. |
| 44 | Opened draft PR #88 and inspected GitHub Actions run 29476291331 | 1 | Both Python 3.10 and 3.13 jobs installed successfully, then reported the same five test failures. Ubuntu correctly rejected PPTX command preflight because no selected Office renderer was installed; five legacy tests had mocked conversion but not the new dependency boundary. |
| 45 | Added command-preflight isolation to the five retry/output tests | N/A | Production preflight and its dedicated coverage were unchanged. Only tests whose subject was mocked converter behavior bypass the unrelated renderer prerequisite. |
| 46 | Exact five failed CI node IDs on Python 3.14 | 0 | 5 passed in 0.13s. |
| 47 | Same five node IDs on Python 3.10 and Python 3.13 | 0 | 5 passed in 0.19s and 5 passed in 0.20s, respectively. |
| 48 | `./.venv/bin/python -m pytest tests/ -q` | 0 | Post-CI-fix full result: 2358 passed, 5 skipped in 20.73s on Python 3.14.6. |

## Failure analysis

### Workspace staging failures

The two renderer failures attempted the exact path
`/Users/jonathanoh/Documents/.folio_pdf_staging/test.pdf`. The managed workspace
cannot write there. These fixtures exercise a production default that is valid
for an installed CLI but must be injected in a sandbox. Replacing the staging
root only in those tests fixed the environmental failure.

### Tier-3 mocked analysis mismatch

The fixture mocked `analyze_interaction_text` and entity resolution, but the new
automatic CLI preflight correctly selected `skip` without a credential. The
generated degraded note therefore lacked `[[Alice Chen]]`, yielding:

`AssertionError: Entity resolution should have produced wikilinks for confirmed entities`

The fixture now bypasses command preflight explicitly; dedicated v1.6 tests
cover real run/skip/fail orchestration and zero-call guarantees.

### Linux renderer-preflight fixture isolation

The first draft-PR CI run failed five legacy CLI tests on both Ubuntu jobs.
Their mocked converters were never reached because the new command preflight
correctly detected that the runner had neither the configured PowerPoint
renderer nor LibreOffice. The tests cover diagram summary output and batch
restart/retry behavior, not renderer availability. They now isolate
`_run_command_preflight` exactly as other mocked command-boundary fixtures do.
The five failures passed on Python 3.10, 3.13, and 3.14, followed by a complete
green local suite. Dedicated dependency and renderer matrices remain active.

### Python 3.10 collection failure

Python 3.10 has no standard-library `tomllib`. The exact collection error was:

`ModuleNotFoundError: No module named 'tomllib'`

Using `tomli` only as the test fallback aligns with the project's Python 3.10
dependency and made the full suite pass.

### Clean-wheel tool bootstrap

The wheel script intentionally invokes the selected interpreter's build tool.
The workspace environment did not yet contain it and reported:

`/Users/jonathanoh/Developer/folio.love/.venv/bin/python: No module named build`

After installing `build`, the same script passed. The wheel itself was installed
into a newly created environment and included `python-pptx` through the base
MarkItDown PPTX extra. The final post-review rerun first failed because the
isolated build environment could not resolve `wheel` through sandbox DNS; the
identical approved network-enabled command passed.

The first aggregate post-commit gate exposed a separate host-selection problem:
without an explicit `PYTHON` override, the script chose the Homebrew system
interpreter instead of the prepared project interpreter and could not execute
the build frontend. The script now defaults to `.venv/bin/python`, retains the
explicit override, and fails early when the selected interpreter is absent.
The corrected direct smoke and the complete 20-gate rerun both passed.

### D.2 production-shape findings

The initial unit tests used a bare `"MAX_TOKENS"` string and ordinary lists.
Fresh adversarial runs with `google-genai` reproduced two defects: the SDK enum
stringifies as `FinishReason.MAX_TOKENS`, and its Pager fetches later pages when
iterated past a short first page. The corrected adapter normalizes enum
name/value shapes and reads only `Pager.page`. Post-fix real-SDK runs reported
`FOLIO_TRUNCATED True` and `PAGER_EXTRA_NETWORK_CALLS 0`.

## Credential and temporary-file record

| Check | Result |
|---|---|
| Live provider or gateway probe | Not run |
| `tests/validation/.env` created | No |
| Repository `.folio.env` created | No |
| Secret present after validation | No |
| Clean-wheel temporary directory | Removed automatically |
| Python 3.10/3.13 test environments | Remain only under `/private/tmp`; not repository content |

## Final handoff boundary

The validated action is to commit, push, and open a **draft** PR for Jonathan
Oh's review. This task does not merge, tag, publish, or directly close issue
#82. Provider-limited lifecycle evidence remains warning-only and strict P3 is
not claimed.
