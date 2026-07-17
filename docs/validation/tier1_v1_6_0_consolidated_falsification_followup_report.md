---
id: tier1_v1_6_0_consolidated_falsification_followup_report
type: atom
status: complete
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 consolidated falsification follow-up report

**Run date:** 2026-07-16
**Branch:** `codex/folio-latest-model-policy-v1-6-0`
**Pull request:** #88
**Implementation gate:** **PASS FOR DRAFT PR UPDATE**
**Strict lifecycle gate:** **WARNING / INCOMPLETE — unchanged**

## Answer-first result

All issues in Claude's consolidated comment are implemented: the current
Anthropic target and compatible request/SDK floor, full Unicode env-record
safety and legacy repair, explicit doctor JSON degradation, named check groups,
v1.5 config-load coverage, PDF batch test isolation, and transparent evidence
correction. The combined focused suite passes `423 passed, 2 skipped`.

The corrected local tree passes the complete suite on Python 3.10, 3.13, and
the local interpreter, plus clean-wheel, manifest, scope, and aggregate gates.
Both GitHub Actions runs for code-bearing commit `feb8704` also pass on Python
3.10 and 3.13. The PR remains draft for maintainer review.

## Finding matrix

| Cluster | Result | Direct evidence |
|---|---|---|
| Current Anthropic model policy | Fixed | Sonnet 5 default/effective target, exact stable registry, lifecycle ranking tests, explicit 4.6 preservation. |
| Current Anthropic request compatibility | Fixed | Exact current IDs omit temperature, private/4.6 IDs retain it, visible text is joined around thinking blocks, and package metadata asserts SDK `>=0.114.0`. |
| Secret truncation and stale-tail graft | Fixed | All splitlines terminators rejected at both write boundaries; U+0085/U+2028 preservation and repair regressions; ordinary duplicates still fail. |
| Doctor JSON and magic slice | Fixed | `degraded` is serialized and derived through named LLM IDs; named local IDs control CLI failures. |
| v1.5 configuration compatibility | Fixed | Representative profiles/routing/providers/conversion fixture loads unchanged. |
| Host-dependent PDF batch unit | Fixed | Command preflight is mocked in the unit test. |
| Validation overclaim | Corrected | Prior “no blockers” statement is explicitly superseded in current validation records without deleting historical evidence. |

## Validation results

| Layer | Command | Result |
|---|---|---|
| Consolidated focus | `./.venv/bin/python -m pytest tests/test_model_policy.py tests/test_llm_providers.py tests/test_config.py tests/test_cli_setup.py tests/test_preflight.py tests/test_cli_doctor.py tests/test_pipeline_integration.py tests/test_packaging.py -q` | PASS — 423 passed, 2 skipped in 14.63s |
| Local full suite | `./.venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | PASS — 2438 passed, 5 skipped in 24.03s |
| Python 3.10 full suite | `/private/tmp/folio-v160-py310-20260715/bin/python -m pytest tests/ -q -p no:cacheprovider` | PASS — 2438 passed, 5 skipped in 26.29s |
| Python 3.13 full suite | `/private/tmp/folio-v160-py313-20260715/bin/python -m pytest tests/ -q -p no:cacheprovider` | PASS — 2438 passed, 5 skipped in 26.69s |
| Clean base wheel | `bash tests/validation/verify_v1_6_plain_install_pptx.sh` | PASS — real PPTX extraction and installed Anthropic 0.117.0 |
| Compilation/whitespace/secrets | `compileall`, `git diff --check`, credential-file absence | PASS |
| Manifest conformance | `scripts/llm-dev verify ...` | PASS — 4/4 |
| Scope gate | `scripts/llm-dev gate-preflight ... --category scope` | PASS — 2/2 |
| Aggregate gate | `scripts/llm-dev gate-preflight ... --all` | PASS — 22/22 |
| Independent adversarial audits | Env repair, model/package, and final consolidated diff audits | PASS — no code blocker; randomized env round trips and thinking-first response shape included |
| GitHub Actions | Commit `feb8704`; runs [`29559576734`](https://github.com/ohjonathan/folio.love/actions/runs/29559576734) and [`29559579300`](https://github.com/ohjonathan/folio.love/actions/runs/29559579300) | PASS — both Python 3.10 and 3.13 jobs green in both runs |

## Security result

- No credential file or live provider secret was used.
- Explicit configured IDs remain unchanged.
- Env writer/parser boundaries are identical.
- Repair is limited to the former writer's extended-terminator corruption
  shape; ordinary selected-name duplicates remain rejected.
- Structured doctor output remains sanitized.

## Handoff boundary

This report authorizes only updating the existing draft PR for maintainer
review. It does not authorize merge, tag, release, PyPI publication, fresh PyPI
verification, issue closure, or review-thread resolution.
