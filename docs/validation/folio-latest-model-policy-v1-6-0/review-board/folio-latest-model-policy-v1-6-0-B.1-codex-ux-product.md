---
id: folio-latest-model-policy-v1-6-0-B.1-codex-ux-product
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.1
role: product
family: codex-ux
evidence_labels_used:
  - static-inspection
status: completed
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks external-family Product review; codex-ux shares the OpenAI provider
canonical_p3_evidence: false
fallback_authorization_ref: user authorization on 2026-07-15 to use provider-limited-review-exception for this PR
---

# Product Review — folio-latest-model-policy-v1-6-0 / B.1 / codex-ux

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `user authorization on 2026-07-15 to use provider-limited-review-exception for this PR`.
> Strict-P3 gap: `tenant policy blocks external-family Product review; codex-ux shares the OpenAI provider`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. User-value assessment

This is the right problem to solve. Issue #82 describes a real first-run failure:
the six-deck job ultimately succeeded, but PPTX extraction support and an
enterprise model mismatch were discovered only after degraded output and repeated
provider errors. The spec addresses that user job directly: prepare Folio once,
learn readiness before output exists, and understand whether analysis will run,
be skipped, or be required.

The primary users are a new operator configuring Folio and a repeat operator
running deck batches or transcript ingest. `folio setup llm` reduces the unsafe
manual secret-file work; `folio doctor` makes readiness inspectable by people and
automation; automatic preflight prevents doctor and execution from disagreeing.
The default graceful path preserves source capture, while `--require-llm` gives
operators an explicit all-or-nothing choice.

The scope is broad but product-coherent. Setup creates the route, doctor explains
it, and conversion enforces it. Keeping explicit model IDs unchanged and making
suggestions advisory avoids surprising users. DOCX and email remaining
LLM-not-applicable also avoids adding work merely because strict mode was named.

## 2. Product-surface cross-reference

### 2.1 Spec-declared user-visible surfaces

| ID | Surface type | Spec reference | User action that reaches it |
|---|---|---|---|
| S-1 | control | §2.1, §4.5 | Run `folio doctor [SOURCE_OR_DIRECTORY]`. |
| S-2 | control | §2.1, §4.5 | Add `--pattern`, `--llm-profile`, `--require-llm`, or `--json`. |
| S-3 | machine-readable state | §4.4–§4.5 | Run doctor with `--json` and read schema `1.0`, `ready`, `llm_mode`, and checks. |
| S-4 | human-readable state/copy | §4.4–§4.5 | Run doctor without `--json` and read ordered readiness checks and remediation. |
| S-5 | control | §2.1, §4.7 | Run `folio setup llm` with optional profile/provider/model/base URL flags. |
| S-6 | hidden input | §4.7 | Enter the API key at the setup prompt. |
| S-7 | state | §4.7 | Use `--skip-network-check` and receive an unverified-network disclosure. |
| S-8 | state/copy | §4.4–§4.6 | Run convert, batch, or transcript ingest with an unavailable optional LLM route and see one command-level skip warning. |
| S-9 | saved warning/state | §4.6, §6.4 | Open a degraded converted note and see `analysis_unavailable`, flagged review state, and skipped audit metadata. |
| S-10 | saved warning/state | §4.6, §6.2 | Open a degraded interaction note and see the existing Analysis Unavailable warning while speaker analytics remain. |
| S-11 | error/state | §4.4–§4.6 | Run with missing local capability or `--require-llm` and receive exit 1 before output. |
| S-12 | advisory copy | §4.3–§4.5 | Inspect an unavailable configured model and see up to three same-provider suggestions without automatic selection. |
| S-13 | disclosure | §2.1, §4.6 | Convert legacy `.ppt` and see reduced-fidelity text disclosure. |
| S-14 | batch state | §4.5, §6.2 | Run a multi-file batch and see one run-level degraded state plus per-file outcomes and summary. |
| S-15 | empty/input state | §4.5 | Run doctor or batch against a pattern with no usable matches. |
| S-16 | not-applicable state | §4.4–§4.5 | Run DOCX or `.eml` work, including with `--require-llm`, and see LLM skipped as not applicable. |
| S-17 | documentation | §4.7–§4.8 | Read README, example configuration, and changelog for setup, gateway, model, and dependency guidance. |

The spec gives exact JSON field names, enums, an example model-unavailable
message, command names, flags, and exit behavior. It does not yet freeze every
human-facing setup confirmation, publication-failure message, batch degraded
banner, or `.ppt` fidelity sentence; PRD-1 records this as a B.2 copy-hardening
item.

### 2.2 Spec-vs-implementation cross-reference

n/a (Phase B — no implementation to cross-reference)

## 3. UX-friction inventory

| ID | Flow step | Friction | Severity | Evidence |
|---|---|---|---|---|
| U-1 | Golden path: `folio setup llm` | The default path is one command plus one hidden-key prompt; provider/model choices are optional rather than mandatory decisions. | minor | static-inspection, spec §4.7 |
| U-2 | Golden path: `folio doctor deck.pptx` | One result combines extraction, renderer, gateway, credential, and model readiness instead of making users interpret several commands. | minor | static-inspection, spec §§4.4–4.5 |
| U-3 | Golden path: six-file batch | One preflight and one degraded banner avoid six repeated model errors or warnings. | minor | static-inspection, spec §§4.4–4.6 |
| U-4 | Edge path: optional model/gateway rejection | Output still succeeds, but the operator must understand that “success” means source capture with analysis pending. The required flag and note warning make that distinction visible. | minor | static-inspection, spec §§4.4–4.6 |
| U-5 | Edge path: strict rejection | `--require-llm` creates an understandable all-or-nothing mode with exit 1 and no partial output. | minor | static-inspection, spec §§4.4–4.5 |
| U-6 | Edge path: setup publication failure | Ordered writes protect the secret, but the exact operator recovery message and disclosure of already-applied non-secret files are not frozen. | should-fix | static-inspection, spec §§3.3, 4.7 |

## 4. Copy review

| ID | Surface | Current copy/contract | Issue | Suggested alternative |
|---|---|---|---|---|
| C-1 | doctor model warning | “Configured model is unavailable; LLM analysis will be skipped.” | Clear, honest, and separates conversion from analysis. | Keep; append one safe remediation and suggestions when present. |
| C-2 | strict failure | Exit 1 before output with structured reason/remediation. | Behavior is clear, but the human headline is not fixed. | “LLM readiness is required, but the selected profile is unavailable. No output was created.” |
| C-3 | degraded batch banner | One command-level skip warning plus per-file success. | Exact wording is unspecified, so implementation could overstate success. | “LLM analysis skipped for this batch; source capture will continue and saved notes will be flagged.” |
| C-4 | setup success | Setup safely publishes config and env files. | No exact confirmation or next step is specified. | “LLM profile ‘{profile}’ configured. Run `folio doctor` before your first batch.” |
| C-5 | `.ppt` disclosure | “Reduced fidelity” is required. | The user-facing sentence is unspecified. | “Legacy .ppt text was extracted from the rendered PDF and may be less complete than native .pptx text.” |
| C-6 | no-source doctor | Installation-wide capability result. | A missing deck dependency could be misread as Folio being unusable for transcripts. | Name the affected workflow: “Not ready for deck conversion”; retain per-check status for other workflows. |

## 5. Accessibility surface

| Concern | Evidence | Severity | Remediation category |
|---|---|---|---|
| All controls are CLI flags or a hidden terminal prompt, so keyboard operation is inherent. | static-inspection, spec §§4.5, 4.7 | minor | keyboard |
| JSON provides a glyph-free, stable alternative for assistive tools and automation. | static-inspection, spec §4.4 | minor | aria/localization-equivalent CLI output |
| Human output should not communicate state only through `✓`, `⚠`, color, or terminal styling. | static-inspection; existing CLI commonly uses symbols | minor | contrast/screen-reader text |
| Fixed reason codes provide localization hooks even though v1.6.0 does not add translations. | static-inspection, spec §4.4 | minor | localization |

## 6. Failure-visibility

| Failure path | User-visible signal | Recovery available? | Evidence |
|---|---|---|---|
| Missing PPTX/PDF/DOCX dependency or renderer | Failed readiness check, remediation, exit 1, no output | Yes: install/enable the named capability and rerun | static-inspection, §§3.1, 4.4–4.5 |
| Missing/invalid enterprise gateway | Default: one skip warning and flagged degraded artifact; strict: failed check and no output | Yes: correct the named environment variable or profile | static-inspection, §§4.2–4.6 |
| Configured model unavailable/inconclusive | Safe reason plus up to three advisory same-provider IDs; no silent change | Yes: explicitly edit/setup a supported ID and rerun | static-inspection, §§4.3–4.5 |
| Optional LLM unavailable | Successful source capture visibly marked analysis unavailable in CLI, note, review state, and metadata | Yes: configure LLM and reprocess | static-inspection, §4.6 |
| Required LLM unavailable | Exit 1 and no output | Yes: resolve readiness or omit strict mode when degraded capture is acceptable | static-inspection, §§4.4–4.5 |
| Setup validation failure | Failure before publishing files; secret remains hidden | Yes: correct inputs and rerun | static-inspection, §4.7 |
| Setup later publication failure | No unignored new secret; temporary files cleaned | Partly: exact applied-file disclosure/recovery copy needs hardening | static-inspection, §§3.3, 4.7 |
| Runtime truncation after successful preflight | Existing distinct Analysis Truncated warning, flagged note, no partial findings | Yes: increase budget/change profile and rerun | static-inspection, §§4.6, 6.2 |

## 7. Issues found

### Blocking

None.

### Should-fix

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| PRD-1 | Several promised human surfaces have behavior but no fixed headline/confirmation copy: degraded batch, strict failure, setup success, setup publication failure, and `.ppt` fidelity. This could make “successful but degraded” output ambiguous across commands. | spec §§4.5–4.7, 6.4 | static-inspection | Read the named sections and compare their behavioral detail with the single exact message in §4.4. | Add a compact copy table before B.2 using the alternatives in §4; keep reason codes as the machine source of truth. |
| PRD-2 | Setup crash safety protects against an unignored secret but does not specify what the operator is told if `.gitignore` or config was replaced before a later write fails. | spec §§3.3, 4.7 | static-inspection | Follow the documented publication order and stop after either of the first two replacements. | Require a safe failure summary naming only which non-secret destinations changed and the exact rerun/recovery action; never echo secret values. |
| PRD-3 | No-source doctor is installation-wide, so a deck-only failure may make `ready: false` look like Folio cannot perform an otherwise viable transcript workflow. | spec §§4.4–4.5 | static-inspection | Run the specified no-source mental model with Poppler absent but transcript dependencies available. | In human output, label affected workflows per failed check; in docs, recommend passing the intended source for an actionable command-specific result. |

### Minor

| ID | Description | Location | Evidence | Reproduction | Suggested action |
|---|---|---|---|---|---|
| PRD-4 | Existing CLI output often leads with Unicode status glyphs; new readiness output could inherit a symbol-only distinction. | `folio/cli.py` current output; spec §4.5 | static-inspection | Inspect existing convert/ingest/batch output. | Always pair glyph/color with words `PASS`, `WARN`, `FAIL`, or `SKIP`. |
| PRD-5 | “Preflight” is accurate engineering language but less direct than “readiness check” in user help and remediation. | spec title and §§4.4–4.5 | static-inspection | Read the command descriptions as a first-time operator. | Keep internal term `preflight`; prefer “readiness check” in help and user copy. |

## 8. Positive observations

- The spec solves the issue's actual first-run journey instead of merely adding
  another diagnostics command.
- Graceful and strict modes are unusually clear: optional provider failure
  preserves source capture, while strict mode guarantees no output.
- One warning per command and saved review flags make degraded success visible
  without overwhelming a six-file batch with repeated provider errors.
- The JSON contract is small, stable, sanitized, and useful for agents without
  replacing readable terminal output.
- Setup avoids secret flags, preserves unrelated configuration, and gives the
  common path a safe default while keeping enterprise routing explicit.
- Explicit IDs and advisory-only suggestions respect operator intent and make
  migration operationally simple.
- The `.ppt` limitation and LLM-not-applicable DOCX/email paths are honest about
  what Folio does and does not promise.

## Verdict

Approve

The spec is product-coherent and closes issue #82's setup, readiness, repeated
model-failure, and graceful-degradation gaps. PRD-1 through PRD-3 should be
folded into the B.2 revision, but none changes the product direction or blocks
the first design review round.

## 10. Notes

This is an authorized same-provider `codex-ux` review on the OpenAI provider.
It is warning-only fallback evidence, claims no external-provider diversity,
and does not certify strict P3. Maintainer review of the draft PR remains the
release gate. No implementation or live provider behavior was evaluated in
Phase B.1.
