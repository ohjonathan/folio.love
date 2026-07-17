---
id: folio-latest-model-policy-v1-6-0-D.4-fix-summary
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.4
role: fix-author
family: gpt
status: completed
provider_limited_fallback: true
canonical_p3_evidence: false
---

# D.4 implementation-review fix summary

## Outcome

All findings raised by the warning-only D.2 review board were accepted and
corrected. No acceptance criterion was weakened. Post-fix local validation is
green with `2358 passed, 5 skipped` on Python 3.10, 3.13, and 3.14.

## Corrections

| Finding | Severity | Correction | Regression evidence |
|---|---|---|---|
| P-1 | Major | Conversion now forces cache misses when the primary **or any usable fallback** is a Google dynamic alias, and carries that decision through pass 1, diagram extraction, and pass 2. | Prepared-route integration asserts `force_miss=True` on all three stages for a stable primary plus `gemini-2.5-latest` fallback; existing cache tests prove force-miss suppresses reads and persists fresh results. |
| P-2 / A-1 | Blocking/Major | A failed exact model lookup no longer turns absence from the first 20 catalog records into a false unavailable result. Only an explicit HTTP 404 is definitive; generic failures plus bounded absence are inconclusive, while an exact bounded-list match remains available. | Target-at-record-21 and non-definitive-error test returns `model_lookup_inconclusive`; explicit-404 paths remain `model_unavailable`; provider/preflight suite passes. |
| P-3 / A-2 | Major | Ingest audit metadata now includes the dated `model_policy_version` and the semantic class of the effective provider/model, including fallback, skip, and runtime-truncation paths. | Integration assertions cover skipped primary, executed fallback, and exact truncated-metadata dictionaries. |
| A-3 | Major | Existing same-provider setup with omitted `--base-url` now preserves a complete process-only API-key/gateway cohort and migrates the safe gateway value into the new env-file plan. | Process-only `CUSTOM_KEY`/`CUSTOM_GATEWAY` migration test validates the plan and resulting env assignments without exposing the gateway in `repr`. |
| A-4 | Minor | Local dependency and renderer inspectors are evaluated lazily. Checks that are irrelevant to the selected source create stable `skip` records without calling the inspector. | A transcript test injects raising PPTX/PDF/DOCX/Poppler/Office inspectors and remains ready in LLM run mode. |
| A-5 / X-1 | Blocking | Google finish reasons are normalized through enum `.name`/`.value` or a suffix-safe string fallback before comparing with `MAX_TOKENS`. Real enum-shaped `FinishReason.MAX_TOKENS` now sets `ProviderOutput.truncated=True`. | Python `Enum` regression matches the production SDK string shape; post-fix adversarial re-review uses the real Google SDK shape. |
| X-2 | Blocking | Google list preflight reads only the Pager's current `page`; it never consumes the auto-paging iterator. Unknown Google iterables are treated as inconclusive rather than risking hidden I/O. | Pager-shaped regression makes iteration raise, asserts it was never entered, and records only the first-page item. Post-fix adversarial re-review repeats the real Pager reproduction. |

## Additional validation hardening

- Env-parser fixtures use neutral selected-variable names so the manifest's
  forbidden-symbol scanner stays strict.
- The setup test file has a narrow manifest exemption for exact provider
  variable names that its non-secret publication assertions must preserve.
- The two tests that exercise PowerPoint staging inject a temporary staging
  directory instead of writing under the operator's home directory.
- The Python 3.10 packaging test uses the supported `tomli` fallback.

## Verification summary

- Provider/preflight post-fix focused suite: 129 passed, 2 skipped.
- Setup post-fix focused suite: 54 passed.
- Converter plus ingest post-fix focused suite: 31 passed.
- Complete suites: 2358 passed, 5 skipped on Python 3.10, 3.13, and 3.14.
- Whitespace and manifest scope checks pass.
- No live credential or provider content call was used.

## Evidence limitation

The fixes close code findings only. They do not repair the tenant-policy gap in
review-family diversity. All D.2/D.5 substitutes remain warning-only,
`canonical_p3_evidence` remains false, and maintainer draft-PR review remains
required.

## Post-D.6 external falsification follow-up (2026-07-16)

Claude's PR #88 review identified three additional areas. Batch invalid-entry
isolation was accepted and fixed. Retired/deprecated suggestion filtering and
missing exact Opus lifecycle records were accepted and fixed; the requested
Sonnet 5 retirement mapping was rejected because Anthropic's exact table maps
Sonnet 4 to 4.6. The v1.5 gateway-example migration hazard was accepted and
fixed through deterministic remediation, docs, and copied-config tests; fatal
default gateway behavior was rejected because it contradicts the frozen
graceful-degradation contract. See `claude_falsification_followup.md` for the
full evidence and direct regression mapping.

## Consolidated external-falsification correction (2026-07-16)

The later consolidated Claude review falsified the preceding decision to keep
4.6 as Folio's current target and found two env-writer corruption paths. All
consolidated issues are now implemented: policy `2026-07-16.2` uses Sonnet 5 as
the effective target/default while truthfully preserving the direct vendor
4-to-4.6 hop; current request shape and SDK floor are compatible; env reader
and writers share all record boundaries with narrow legacy repair; doctor JSON
has explicit degradation; positional slicing is removed; representative v1.5
config loading and host-isolated PDF batch behavior are tested. The paired
consolidated follow-up and Tier-1 quartet supersede the earlier readiness call.
