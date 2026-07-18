---
id: folio-latest-model-policy-v1-6-0-B.2-codex-ux-product
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.2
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

# Product Review — folio-latest-model-policy-v1-6-0 / B.2 / codex-ux

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `user authorization on 2026-07-15 to use provider-limited-review-exception for this PR`.
> Strict-P3 gap: `tenant policy blocks external-family Product review; codex-ux shares the OpenAI provider`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. User-value assessment

Spec v1.3 preserves the right user outcome and now makes its recovery experience
precise enough to implement consistently. A new operator can configure one LLM
profile without placing a secret on the command line, inspect source-specific
readiness before output exists, and understand whether Folio will run analysis,
visibly continue without it, or stop because strict mode was requested.

The six-deck issue #82 journey is handled as one coherent product flow: the base
install supports native PPTX extraction, setup creates a safe route, doctor
explains that route, and a single command-level readiness decision prevents
repeated provider failures. Explicit model IDs remain under operator control,
enterprise gateways fail closed, and optional LLM failure still preserves useful
source capture with unmistakable review flags.

The amended spec also resolves the principal ambiguity from B.1: successful but
degraded work cannot look equivalent to fully analyzed work. Human output, saved
notes, review state, metadata, and exit behavior all communicate the distinction.

The v1.3 security and peer-review clarifications introduce no Product
regression. Refusing a tracked or intent-to-add `.folio.env` before the secret
prompt prevents an unsafe setup state and gives the operator a deliberate
recovery action. Deterministic omitted-profile selection removes guesswork,
exact JSON and call-count boundaries strengthen automation expectations, and
literal-value round-trip preservation prevents surprising credential or gateway
changes.

## 2. Product-surface cross-reference

### 2.1 Spec-declared user-visible surfaces

| ID | Surface type | Spec reference | User action that reaches it |
|---|---|---|---|
| S-1 | control | §2.1, §4.5 | Run `folio doctor [SOURCE_OR_DIRECTORY]` with optional pattern, profile, strict, or JSON controls. |
| S-2 | human-readable state | §4.4–§4.5 | Read ordered readiness checks whose status always includes `PASS`, `WARN`, `FAIL`, or `SKIP`. |
| S-3 | machine-readable state | §4.4–§4.5 | Run doctor with `--json` and consume the stable `1.0` envelope, overall decision, and sanitized checks. |
| S-4 | workflow guidance | §4.5 | Run doctor without a source and see which workflows each installation-wide check affects plus a source-specific rerun command. |
| S-5 | control | §2.1, §4.7 | Run `folio setup llm` with optional profile, provider, model, gateway, or network-skip controls. |
| S-6 | hidden input | §4.7 | Enter an API key through the hidden prompt; no plaintext secret flag exists. |
| S-7 | setup state/copy | §4.5, §4.7 | Receive exact success guidance, including the selected profile and the doctor command to run next. |
| S-8 | setup recovery | §4.5, §4.7 | If a later publication step fails, see only changed destination paths and an explicit rerun action, never a secret value. |
| S-9 | degraded command state | §4.4–§4.6 | Run convert, batch, or transcript ingest with an optional unavailable LLM route and see one exact command-level skip warning. |
| S-10 | saved warning/state | §4.6, §6.2, §6.4 | Open degraded output and see analysis unavailable, pending/flagged review state, and skipped audit metadata without partial findings. |
| S-11 | strict error/state | §4.4–§4.6 | Use `--require-llm` and receive exact exit-1 copy before any output is created when the route is unavailable. |
| S-12 | advisory state | §4.3–§4.5 | Inspect an unavailable model and see up to three same-provider suggestions without automatic substitution. |
| S-13 | fidelity disclosure | §4.5–§4.6 | Convert legacy `.ppt` and see the exact reduced-fidelity warning relative to native PPTX. |
| S-14 | batch state | §4.5–§4.6 | Run a multi-file batch and receive one readiness decision, one degraded warning when applicable, per-file outcomes, and a summary. |
| S-15 | not-applicable state | §4.4–§4.5 | Run DOCX or `.eml` work and see the LLM stage skipped as not applicable, including under strict mode. |
| S-16 | setup safety refusal | §4.7 | Attempt setup when `.folio.env` is tracked or intent-to-add and receive safe untracking instructions before any secret prompt or publication. |
| S-17 | deterministic setup selection | §4.7 | Omit `--profile` and update the routed primary, an existing `default`, or a new `default` in that documented order. |
| S-18 | documentation | §4.7–§4.8 | Read setup, gateway, model, dependency, and legacy-format guidance in the README, example config, and changelog. |

The amended spec freezes all high-impact operator messages, including setup's
partial-publication recovery, while retaining stable reason codes as the machine
source of truth.

### 2.2 Spec-vs-implementation cross-reference

n/a (Phase B — no implementation to cross-reference)

## 3. UX-friction inventory

| ID | Flow step | Friction | Severity | Evidence |
|---|---|---|---|---|
| U-1 | Golden path: `folio setup llm` | One command and one hidden-key prompt establish a profile; defaults avoid forcing unnecessary choices. | minor | static-inspection, spec §4.7 |
| U-2 | Golden path: setup completion | The success sentence names the profile and provides the exact source-independent doctor command to run next. | minor | static-inspection, spec §§4.5, 4.7 |
| U-3 | Golden path: source-specific doctor | Extraction, renderer, credential, gateway, and model checks are presented in one decision before output. | minor | static-inspection, spec §§4.4–4.5 |
| U-4 | Golden path: six-file batch | Discovery and de-duplication precede one readiness probe, avoiding repeated warnings or model errors. | minor | static-inspection, spec §4.5 |
| U-5 | Edge path: optional model/gateway rejection | The exact warning says analysis was skipped, source capture continues, and saved output is flagged, so degraded success is not ambiguous. | minor | static-inspection, spec §§4.5–4.6 |
| U-6 | Edge path: strict rejection | Exact copy states that readiness was required and no output was created. | minor | static-inspection, spec §§4.5–4.6 |
| U-7 | Edge path: setup publication failure | The user is told which destination paths changed and to correct the reported problem and rerun setup; secret values remain hidden. | minor | static-inspection, spec §§4.5, 4.7 |
| U-8 | Edge path: no-source doctor | Installation-wide checks name affected workflows and prompt a source-specific rerun, preventing a deck-only failure from implying all Folio work is unavailable. | minor | static-inspection, spec §4.5 |
| U-9 | Edge path: tracked secret destination | Setup stops before asking for a secret, explains that the env file must first be removed from Git tracking, and never mutates the index automatically. | minor | static-inspection, spec §4.7 |
| U-10 | Golden path: omitted setup profile | The documented route-primary/default/new-default order makes the target predictable without requiring an extra flag. | minor | static-inspection, spec §4.7 |

No flow contains a release-blocking dead end or unresolved major friction. The
remaining minor friction is intrinsic to explicit readiness and secret handling.

### B.1 Product-finding closure

| B.1 ID | v1.3 status | Product result |
|---|---|---|
| PRD-1 | §4.5 freezes the strict, degraded, setup-success, setup-partial-publication, and legacy-`.ppt` messages. | Closed. Degraded success and high-impact recovery copy are implementation-testable. |
| PRD-2 | §§4.5 and 4.7 require changed-path-only disclosure, an exact rerun instruction, secret redaction, prior-env preservation, and temporary-file cleanup. | Closed. Partial publication has a safe, actionable recovery state. |
| PRD-3 | §4.5 labels affected workflows and recommends `folio doctor SOURCE_OR_DIRECTORY` for an exact decision. | Closed. Installation readiness no longer overstates workflow impact. |
| PRD-4 | §4.5 requires literal status words and permits color/glyphs only as supplements. | Closed. State does not depend on color or Unicode symbols. |
| PRD-5 | User-facing high-impact copy uses “readiness”; “preflight” remains an internal design term. | Closed. Operator language is direct while engineering terminology remains precise. |

## 4. Copy review

| ID | Surface | Required copy | Assessment |
|---|---|---|---|
| C-1 | strict LLM rejection | `LLM readiness is required, but the configured route is unavailable. No output was created.` | Clear, causal, and explicit about the absence of output. |
| C-2 | degraded conversion/batch/ingest | `LLM analysis was skipped. Source capture continues, and the saved output is flagged for review.` | Clearly distinguishes useful source capture from completed analysis. |
| C-3 | setup success | `LLM profile NAME configured. Run folio doctor --llm-profile NAME before converting content.` | Confirms the changed object and gives one concrete next step. |
| C-4 | setup partial publication | `Setup could not finish. The following paths changed: PATHS. No secret value is shown. Correct the reported problem and rerun folio setup llm.` | Honest about partial state, preserves secrecy, and gives a deterministic recovery action. |
| C-5 | legacy `.ppt` | `Legacy .ppt text is extracted from a rendered PDF and may have lower fidelity than native .pptx extraction.` | Accurately sets format-specific expectations without implying total failure. |
| C-6 | unavailable model | `Configured model is unavailable; LLM analysis will be skipped.` | Concise and non-coercive; bounded suggestions remain advisory. |
| C-7 | tracked env refusal | Safe instructions to remove `.folio.env` from tracking before rerunning setup; no secret prompt, content inspection, or automatic untrack occurs. | Actionable and appropriately conservative without exposing or mutating user data. |

`NAME` and `PATHS` are clearly implementation-time substitutions, and §4.7
limits `PATHS` to destination paths. No required message exposes credentials,
silently changes a model, or overstates analysis completion.

## 5. Accessibility surface

| Concern | Evidence | Severity | Remediation category |
|---|---|---|---|
| CLI controls and the secret prompt are keyboard-operable by design. | static-inspection, spec §§4.5, 4.7 | minor | keyboard |
| Every human check includes `PASS`, `WARN`, `FAIL`, or `SKIP`; glyph and color cannot carry state alone. | static-inspection, spec §4.5 | minor | contrast/screen-reader text |
| Stable JSON provides a plain-text, glyph-free interface for assistive tooling and automation. | static-inspection, spec §4.4 | minor | machine-readable alternative |
| Sanitized reason/remediation records convey both state and recovery without requiring visual layout. | static-inspection, spec §§4.4–4.5 | minor | screen-reader text/localization |
| Stable reason codes provide future localization hooks while exact English copy remains testable for v1.6.0. | static-inspection, spec §4.4 | minor | localization |

The amendment directly closes B.1's symbol-only concern. No additional
accessibility surface is unresolved at specification level.

## 6. Failure-visibility

| Failure path | User-visible signal | Recovery available? | Evidence |
|---|---|---|---|
| Missing source-relevant dependency or renderer | `FAIL`, safe reason/remediation, exit 1, and no output; no-source mode also names affected workflows | Yes: install or enable the named capability and rerun source-specific doctor | static-inspection, §§3.1, 4.4–4.5 |
| Missing or invalid explicit enterprise gateway | Default: exact analysis-skipped warning and flagged output; strict: exact readiness-required error and no output | Yes: correct the named profile/environment route and rerun | static-inspection, §§4.2–4.6 |
| Configured model unavailable or inconclusive | Safe reason plus at most three advisory same-provider IDs; no silent selection | Yes: explicitly select a supported ID and rerun readiness | static-inspection, §§4.3–4.5 |
| Optional LLM unavailable | CLI warning, pending/flagged saved state, Analysis Unavailable note, skipped audit metadata, and zero later provider calls | Yes: configure the route and reprocess | static-inspection, §§4.4–4.6 |
| Required LLM unavailable | Exact exit-1 message before target creation | Yes: restore readiness or omit strict mode when degraded capture is acceptable | static-inspection, §§4.4–4.6 |
| Setup validation failure | Failure before publication; hidden input and sanitized provider results prevent secret disclosure | Yes: correct the reported input/profile and rerun | static-inspection, §4.7 |
| `.folio.env` already tracked or intent-to-add | Safe refusal before the hidden prompt or publication; setup does not inspect content or alter the index | Yes: explicitly remove the path from tracking, then rerun setup | static-inspection, §4.7 |
| Setup later publication failure | Exact changed-path-only message, rerun instruction, prior env preservation on secret-replace failure, and temporary-file cleanup | Yes: correct the reported problem and rerun setup | static-inspection, §§4.5, 4.7 |
| Legacy `.ppt` fidelity limitation | Exact warning explains rendered-PDF extraction and relative fidelity | Yes: prefer native `.pptx` when fidelity matters | static-inspection, §§4.5–4.6 |
| Runtime truncation after successful readiness | Existing distinct Analysis Truncated warning, pending/flagged state, and no partial findings | Yes: adjust budget/profile and rerun | static-inspection, §§4.6, 6.2 |

## 7. Issues found

### Blocking

None.

### Should-fix

None.

### Minor

None.

## 8. Positive observations

- The v1.3 spec retains every B.1 Product closure as a precise,
  testable operator contract without expanding release scope.
- The tracked-env guard fails early, avoids soliciting a secret that cannot yet
  be published safely, and leaves the operator in control of Git history.
- Deterministic omitted-profile selection makes repeat setup behavior
  predictable while refusing to silently repair invalid routing.
- Exact JSON shape, probe bounds, and literal env-value round trips strengthen
  trust for both human operators and automation without adding interface noise.
- Setup, doctor, and automatic command readiness now read as one journey rather
  than independent tools with potentially conflicting decisions.
- Exact graceful and strict messages prevent the most consequential ambiguity:
  whether a successful command also produced LLM analysis.
- Partial setup publication is unusually transparent and safe: users learn what
  changed, what to do next, and never see a secret value.
- Word-based statuses, stable JSON, and sanitized remediation provide useful
  accessibility and automation paths from the same underlying report.
- Workflow labels make no-source doctor useful for installation diagnosis
  without implying that one unavailable document path disables unrelated work.
- The design preserves operator agency by retaining explicit model IDs and
  keeping suggestions advisory.

## Verdict

Approve

Spec v1.3 closes PRD-1 through PRD-5 and defines a coherent, accessible, and
recoverable human experience for setup, readiness, graceful degradation, strict
failure, tracked-secret refusal, deterministic profile selection, and
legacy-format disclosure. The v1.3 clarifications introduce no Product
regression, and no Product issue remains for Phase B.2.

## 10. Notes

This is an authorized same-provider `codex-ux` review on the OpenAI provider.
It is warning-only fallback evidence, claims no external-provider diversity,
and does not certify strict P3. Maintainer review of the draft PR remains the
release gate. This Phase B.2 review used static inspection of spec v1.3 only;
implementation behavior and live provider responses were not evaluated.
