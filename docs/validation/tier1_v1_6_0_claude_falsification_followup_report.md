---
id: tier1_v1_6_0_claude_falsification_followup_report
type: atom
status: active
ontos_schema: 2.2
curation_level: 0
generated_by: codex
---

# Tier 1 v1.6.0 Claude falsification follow-up report

> **Superseded result notice (2026-07-16):** The later consolidated review
> found real Sonnet-policy and env-writer blockers after this report passed.
> Retain the results below as historical evidence; the consolidated follow-up
> report is the current readiness record.

**Run date:** 2026-07-16
**Branch:** `codex/folio-latest-model-policy-v1-6-0`
**Pull request:** #88
**Implementation gate:** **PASS FOR DRAFT PR REVIEW**
**Strict lifecycle gate:** **WARNING / INCOMPLETE — unchanged**

## Answer-first result

Claude's three PR findings were all reproduced. Batch invalid-entry isolation
was accepted in full. Model-lifecycle and gateway findings were accepted in
part: the actual ranking, coverage, and upgrade-clarity defects are fixed;
requested Sonnet 5 retirement substitution and fatal default gateway behavior
were rejected using primary provider evidence and the frozen v1.6 contract.

The corrected local tree passes focused tests, the complete suite on Python
3.10, 3.13, and 3.14, and a clean base-wheel real-PPTX extraction smoke. No
credential or live content request was used. This follow-up does not authorize
merge, tag, release, PyPI publication, or issue closure.

## Finding matrix

| Review claim | Decision | Evidence |
|---|---|---|
| Batch preflight is union-wide and one invalid match aborts valid files | PASS / fixed | Valid survivors are partitioned before preflight; mixed and all-invalid regressions pass. |
| Retired model can rank first and Opus lifecycle coverage is absent | PASS / fixed | Lifecycle IDs classify non-stable, are excluded from provider suggestions, and exact Opus 4/4.1 records are tested. |
| Sonnet 4 must map to Sonnet 5 | Rejected as stated | Anthropic's exact retirement table maps Sonnet 4 to 4.6; Sonnet 5 is a separate migration with documented request changes. |
| v1.5 gateway example creates an upgrade hazard | PASS / fixed | Breaking/migration notes and exact copied-config default/strict tests added. |
| Missing configured gateway must make default `ready:false` | Rejected as stated | Frozen contract intentionally permits safe degraded capture by default; strict mode is fatal. Both paths prevent provider construction/public fallback. |

## Validation results

| Layer | Command | Result |
|---|---|---|
| Focused review regressions | `./.venv/bin/python -m pytest -q tests/test_cli_batch.py tests/test_model_policy.py tests/test_preflight.py tests/test_cli_doctor.py tests/test_llm_providers.py` | PASS — 183 passed, 2 skipped in 13.05s |
| Python 3.14.6 full suite | `./.venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | PASS — 2373 passed, 5 skipped in 23.20s |
| Python 3.10.20 full suite | `/private/tmp/folio-v160-py310-20260715/bin/python -m pytest tests/ -q -p no:cacheprovider` | PASS — 2373 passed, 5 skipped in 25.28s |
| Python 3.13.12 full suite | `/private/tmp/folio-v160-py313-20260715/bin/python -m pytest tests/ -q -p no:cacheprovider` | PASS — 2373 passed, 5 skipped in 24.68s |
| Clean base wheel / real PPTX | `bash tests/validation/verify_v1_6_plain_install_pptx.sh` | PASS — `plain-install-pptx: PASS` |
| Compilation | `./.venv/bin/python -m compileall -q folio` | PASS |
| Whitespace | `git diff --check` | PASS |
| Credential cleanup | `.folio.env` and `tests/validation/.env` absence checks | PASS |
| Manifest conformance | `scripts/llm-dev verify frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml` | PASS — 4/4 |
| Scope gate | `scripts/llm-dev gate-preflight ... --category scope` | PASS — 2/2 after generated-artifact cleanup |
| Aggregate release gate | `scripts/llm-dev gate-preflight ... --all` | PASS — 20/20 |
| Independent final diff audit | Read-only sub-agent audit plus focused rerun | PASS — no code, security, scope, or test-adequacy blocker; two documentation labels corrected |
| GitHub Actions on code-bearing commit `7161eed` | Run `29506591868` | PASS — Python 3.10 and 3.13 jobs both completed successfully |

## Security and compatibility result

- A configured gateway URL is still required-if-present and validated before
  any provider client is resolved.
- Missing or invalid gateway values have zero public-endpoint fallback.
- Process and env-file credential cohorts remain non-mixing.
- Explicit model IDs remain verbatim in configuration and requests.
- Retired/deprecated suggestions are advisory and capped; no automatic model
  upgrade was introduced.

## Handoff boundary

The corrected tree is committed and pushed to draft PR #88. Aggregate local
gates and code-bearing-commit CI are green. The PR must remain draft for
Jonathan Oh's review; no merge, tag, release, PyPI publication, or direct issue
closure is authorized.
