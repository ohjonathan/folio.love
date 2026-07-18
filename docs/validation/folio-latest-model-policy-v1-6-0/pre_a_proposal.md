---
id: folio_latest_model_policy_v1_6_0_pre_a_proposal
deliverable_id: folio-latest-model-policy-v1-6-0
phase: "-A.source"
role: proposal-author
family: codex
status: proposed
---

# Folio v1.6.0 readiness, setup, and model-policy proposal

> **Historical baseline notice (2026-07-16):** This proposal preserves the
> original 2026-07-15 decision record. Spec v1.4 and the consolidated PR #88
> falsification follow-up supersede its Anthropic default and doctor-envelope
> details with Sonnet 5 and an explicit `degraded` field.

## Recommendation

Ship the issue #82 work as one v1.6.0 reliability design. Folio should use a
curated, provider-specific stable model as each provider's setup default; allow
provider-defined `latest` aliases only when an operator configures the alias
verbatim; and never resolve, rewrite, or substitute a configured model ID.
The same command-scoped readiness service should power `folio doctor`,
`convert`, `batch`, and transcript `ingest`. It should decide, before any
output is created, whether local extraction can run and whether LLM work will
run, visibly degrade, or fail under `--require-llm`.

This is not a bundle of independent conveniences. Model policy determines what
preflight probes; credential cohorts determine which endpoint preflight may
contact; setup creates those profiles and cohorts; preflight determines whether
later provider calls are permitted; and output/cache metadata must preserve the
decision. Splitting these surfaces would leave unsafe intermediate states—for
example, a new gateway setting interpreted by an old fallback rule, or a doctor
that reports a different result from conversion.

## Problem and evidence

Folio already has the right product principle—source capture should survive
optional LLM unavailability—but readiness is currently discovered late and in
several different places.

- A plain wheel currently depends on `markitdown>=0.1`, while PPT/PPTX text is
  sent through MarkItDown. The package does not request MarkItDown's PPTX extra,
  so installation success does not prove PPTX extraction capability
  (`pyproject.toml:project.dependencies`; `folio/pipeline/text.py:_extract_pptx`).
- The default Anthropic model is duplicated in profile defaults, legacy config
  migration, slide analysis, and diagram extraction. The dated
  `claude-sonnet-4-20250514` default remains in active runtime paths
  (`folio/config.py:LLMProfile`, `folio/config.py:LLMConfig`,
  `folio/config.py:FolioConfig.load`, `folio/pipeline/analysis.py:analyze_slides`,
  `folio/pipeline/diagram_extraction.py:analyze_diagram_pages`). The deliverable
  manifest records that this model is retired and identifies
  `claude-sonnet-4-6` as active as of 2026-07-15, based on Anthropic's
  [model-deprecation documentation](https://platform.claude.com/docs/en/docs/about-claude/model-deprecations).
- Provider preflight returns `str | None`; the converter catches exceptions and
  emits warning strings. It neither produces a reusable decision nor prevents
  later provider entry points from trying again
  (`folio/llm/types.py:AnalysisProvider.preflight`;
  `folio/converter.py:FolioConverter._run_profile_preflight`).
- `convert` creates the target directory before provider preflight, and `batch`
  invokes the converter once per file. A six-file batch can therefore repeat
  the same profile probe and discover failure after output-side effects
  (`folio/converter.py:FolioConverter.convert`; `folio/cli.py:batch`).
- Transcript ingest performs analysis and then entity resolution as separate
  LLM-capable stages. A first-stage rejection is not a command-wide circuit
  breaker for the second stage (`folio/ingest.py:ingest_source`;
  `folio/pipeline/interaction_analysis.py:_run_with_fallback`;
  `folio/pipeline/entity_resolution.py:resolve_interaction_entities`).
- An explicitly configured gateway name is currently resolved from the process
  environment only. A missing or malformed value returns `None`, after which
  provider clients use their public SDK default. That is unsafe for enterprise
  credentials (`folio/llm/providers.py:_resolve_base_url` and each provider's
  `create_client`).
- Configuration stores environment-variable names but has no top-level
  `env_file` or source-cohort rule (`folio/config.py:LLMProfile`,
  `folio/config.py:FolioConfig.load`). The historical profile contract requires
  environment-referenced secrets and transient-only fallbacks, but does not
  define env-file precedence (`docs/specs/v0.4.0_multi_provider_llm_support_spec.md:3.3`,
  `:3.5`, and `:5.3`).
- Audit foundations already exist. Conversion and ingest write provider/model
  metadata, and analysis caches invalidate when provider or configured model
  changes (`folio/converter.py:FolioConverter.convert` near `llm_meta`;
  `folio/ingest.py:ingest_source` near `llm_metadata`;
  `folio/pipeline/analysis.py:_load_cache`;
  `folio/output/frontmatter.py:generate`). v1.6.0 should extend those contracts,
  not replace them.
- DOCX conversion is intentionally deterministic and skips slide images and LLM
  analysis (`folio/converter.py:FolioConverter._convert_document`;
  `tests/test_docx_conversion.py:test_docx_conversion_uses_document_path_and_skips_slide_images`).
  Transcript ingest already emits a visible degraded note when analysis is
  unavailable, and v1.5.2 distinguishes provider truncation from general
  unavailability (`folio/ingest.py:_degraded_analysis_result`;
  `tests/test_ingest_integration.py:test_ingest_preserves_truncation_state_in_result_note_and_metadata`).

The manifest and tracker already define this as one cross-cutting release and
require a clean-wheel, real-PPTX check plus regression coverage for v1.5.2
truncation (`frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:summary`,
`:regression_guards`, and `:gate_prerequisites`;
`docs/trackers/folio-latest-model-policy-v1-6-0.md:Phase 0 scope audit`).

## Goals

1. Make a plain v1.6.0 installation capable of extracting a real PPTX by
   changing the base dependency to `markitdown[pptx]>=0.1`.
2. Give operators one stable, machine-readable readiness interface that checks
   the actual source set and selected profile before output exists.
3. Make local dependency failure fatal, while preserving successful,
   visibly degraded non-LLM conversion as the default and offering strict LLM
   readiness through `--require-llm`.
4. Ensure a rejected command performs zero later analysis, diagram, fallback,
   or entity-resolution provider calls.
5. Make model lookup bounded, structured, advisory, and provider-specific;
   preserve every explicitly configured ID verbatim.
6. Prevent enterprise credentials from reaching a public provider endpoint
   because of missing, invalid, or cross-source gateway configuration.
7. Provide a safe interactive setup path without adding plaintext-secret CLI
   arguments or writing secrets into `folio.yaml`.
8. Preserve reproducibility through explicit model-policy, preflight, output,
   and cache audit metadata.

## Explicit non-goals

- Automatically upgrading, rewriting, or substituting an operator's model ID.
- Treating `latest` as a provider-neutral concept or making a dynamic alias the
  default.
- Downloading or installing system dependencies from `doctor` or setup.
- Storing secrets in `folio.yaml`, command history, logs, JSON output, cache
  files, frontmatter, or remediation text.
- Probing every configured profile or an unbounded model catalog on every run.
- Changing transient/permanent runtime fallback semantics beyond preventing
  calls after command-level preflight rejection.
- Adding OCR, changing extraction quality policy, redesigning renderers, or
  expanding LLM policy to unrelated commands.
- Altering v1.5.2 truncation retry ceilings, acceptance rules, warning shape, or
  metadata fields.

## Options considered

| Option | Benefits | Costs and failure modes | Disposition |
|---|---|---|---|
| Stable pinned defaults | Reproducible outputs and cache behavior; retirement can be handled as an explicit release policy update. | Requires Folio releases or warnings to keep the curated table current. | Adopt as the default foundation. |
| Provider-specific explicit latest aliases | Respects real provider semantics; advanced users can choose freshness and accept drift. | Dynamic aliases may change without config changes and weaken cache reproducibility. | Support only when configured verbatim; apply dynamic-alias audit/cache rules. |
| Latest-by-default | Minimizes manual model updates. | Changes behavior without a Folio/config change, differs by provider, complicates incident rollback, and can silently invalidate analytical comparability. | Reject. |
| Warning-only doctor | Easy to add without changing runtime control flow. | Doctor and execution can disagree; conversion may create output before discovering fatal local problems; repeated provider calls continue after rejection. | Reject as the sole behavior. Doctor may emit warnings, but automatic preflight must enforce the same decision. |

The recommended policy is therefore provider-specific but conservative:

- Anthropic uses an active dateless pinned snapshot as its curated default.
  Anthropic documents model listing separately through its bounded
  [Models API](https://platform.claude.com/docs/en/api/models/list); a dateless
  Claude 4.6 identifier must not be described as an evergreen alias.
- OpenAI uses a curated explicit current ID. Folio should not invent a
  provider-wide `latest` convention. Lookup/list behavior follows the official
  [model catalog](https://developers.openai.com/api/docs/models) and
  [Models API contract](https://platform.openai.com/docs/api-reference/models/object?lang=curl).
- Google uses a curated stable ID by default. A documented `*-latest` alias is
  permitted only when explicitly configured, with its dynamic semantics made
  visible. Lookup/list behavior follows Google's [Models API](https://ai.google.dev/api/models)
  and [model lifecycle documentation](https://ai.google.dev/gemini-api/docs/models).

## Proposed high-level behavior

### One readiness decision per command

Introduce one implementation-neutral readiness service whose input is the
loaded config, command kind, source inventory, selected route/profile, strictness,
and network-check policy. Its immutable result is passed to every downstream
stage. `doctor` renders it; `convert`, `batch`, and transcript `ingest` enforce
it. No downstream stage independently re-probes a profile already represented
by the result.

The service runs after CLI/config/source validation but before creating target
directories, temporary output under a target, cache files, registry changes,
or notes. For a batch, source discovery, empty/duplicate filtering, and the
union of applicable dependency checks occur first; each unique selected
primary/fallback profile is probed at most once for the entire command. Six
files using one profile therefore cause one profile probe, not six.

### `folio doctor`

The interface is:

```text
folio doctor [SOURCE_OR_DIRECTORY] [--pattern GLOB]
             [--llm-profile PROFILE] [--require-llm] [--json]
```

Without a source, doctor reports installation/config capability: config parse
and route integrity, base extraction modules, Poppler, configured renderer, and
the selected default profile. With a file or directory, it narrows extraction
and renderer checks to the discovered source types. `--pattern` applies only to
a directory. An empty match is a user/input failure, not readiness success.

Checks have stable IDs, deterministic ordering, status `pass`, `warn`, `fail`,
or `skip`, a sanitized summary, and zero or more sanitized remediation records.
The JSON contract is versioned independently from the package:

```json
{
  "schema_version": "1.0",
  "ready": true,
  "llm_mode": "skip",
  "checks": [
    {
      "id": "llm.model",
      "status": "warn",
      "summary": "Configured model is unavailable; conversion will continue without LLM analysis.",
      "remediations": [
        {
          "code": "choose-configured-model",
          "message": "Choose one of the advisory model IDs or keep the configured ID."
        }
      ]
    }
  ]
}
```

`llm_mode` is the command decision `run`, `skip`, or `fail`. `ready` means all
checks required for the requested command and strictness can proceed. An
unusable LLM route, including an explicit gateway that is missing or invalid,
produces `llm_mode: skip`, a warning, and `ready: true` in default mode; it
produces `llm_mode: fail` and `ready: false` under `--require-llm`. In both
cases the route fails closed: no provider client is constructed and there is
no fallback to a public endpoint. Missing applicable local dependencies or a
globally unparseable configuration are always `fail` and make `ready` false.
An inapplicable LLM stage also uses `llm_mode: skip` with a distinct safe reason
code. Checks not performed because an earlier safety check failed are `skip`.
Text and JSON render the same result, and exit status follows `ready` rather
than whether any warning exists.

JSON and logs must not include secret values, partial keys, credential lengths,
raw provider exception bodies, response headers, query strings, full custom
gateway URLs, or environment-file contents. Safe fields include provider,
profile, configured model ID, environment-variable name, status code category,
and a redacted endpoint classification such as `public` or `custom`.

### Automatic preflight and degraded conversion

`convert`, `batch`, and transcript `ingest` gain `--require-llm` and invoke the
same service once. Their policy is:

| Readiness result | Default mode | `--require-llm` |
|---|---|---|
| Applicable local dependency missing; renderer unavailable; globally unparseable config | Fail before output; nonzero exit | Same |
| Selected LLM profile unavailable, unauthorized, model unavailable, bounded probe inconclusive, or explicit gateway missing/invalid | Fail closed for provider routing; continue with a visible degraded artifact and successful command exit | Fail before output; nonzero exit |
| LLM not applicable to the source path (for example current DOCX conversion) | Continue with explicit `skipped` audit state | `--require-llm` does not invent LLM work; the decision remains `skip` with a not-applicable reason |
| All required checks pass | Run normally | Run normally |

An optional LLM rejection opens a command-wide circuit breaker. Pass 1, diagram
analysis, Pass 2, transcript analysis, entity soft matching, fallback
providers, and any future stage using the shared context must consume the
degraded decision and make no provider calls. The artifact must preserve source
text/images as the existing pipeline permits, mark analysis unavailable in the
body and review state, and include a sanitized reason code. Batch output must
show the run-level degraded state and per-file success; it must not repeat the
same warning as though each file failed independently.

This generalizes ingest's existing degraded-note behavior without changing the
distinct v1.5.2 `analysis_truncated` path. A response that truncates after a
successful preflight remains a runtime truncation event and follows the current
retry/flagging contract; it is not relabeled as preflight unavailability.

### Structured provider preflight and advisory suggestions

Replace warning strings with a structured provider-preflight result containing
provider, configured model (verbatim), outcome/reason code, probe method,
boundedness metadata, retirement/policy warnings, and zero to three advisory
model IDs. Provider adapters may use their native lookup and a bounded first
page/list operation. They must use a short timeout, no SDK retries beyond the
explicit bounded policy, no analysis prompt, and no fallback provider.

Suggestions are informational. They must be drawn from the same provider,
deduplicated, deterministically ordered, limited to three, and filtered to the
extent the provider's metadata supports the capability Folio needs. An empty
or permission-limited listing is valid structured evidence, not permission to
guess. Folio must never pass a suggestion to analysis unless the operator later
changes configuration.

The model-policy registry is the single source for provider defaults,
stable/dynamic classification, known retirement warnings, policy version, and
documentation links. Explicit configured values bypass default selection but
still receive warnings. Policy never expands an alias into a different request
ID. Provider-reported response model IDs may be recorded as observations, not
as config rewrites.

### Setup

Add:

```text
folio setup llm [--profile NAME] [--provider PROVIDER] [--model ID]
                [--base-url URL] [--skip-network-check]
```

Setup creates a minimal valid `folio.yaml` when absent or updates only the
selected profile and the minimum routing needed to make a new config usable.
It preserves unrelated config and existing routes. Provider and model omitted
by the user come from the centralized stable policy; a model supplied by the
user is written verbatim. `--base-url` is permitted because it is not a secret,
but it is validated and sanitized in diagnostics.

The API key is collected only through hidden interactive input. There is no
plaintext secret flag, environment echo, confirmation echo, or secret in the
generated YAML. Unless `--skip-network-check` is set, setup validates the
candidate credential/gateway/model with the same bounded provider preflight
before publishing changes. Skipping the check is explicit and leaves an audit
message that network/model availability was not verified; it does not skip URL,
path, or config validation.

Setup refuses a symlink for `.folio.env` and for any file it would replace in a
security-sensitive write path. It stages complete contents in the destination
directory, sets `.folio.env` to mode 0600, fsyncs as appropriate, and atomically
replaces regular files. It ensures `.folio.env` is covered by an effective
gitignore rule without deleting or reordering unrelated rules. Validation must
cover failure before and during publication so a secret is not left in a
temporary or partially written file.

### Env-file credential cohorts

Add top-level:

```yaml
env_file: .folio.env
```

The path is resolved relative to the config file, is not recursively
interpolated, and is read only for the environment-variable names referenced by
profiles that participate in the selected primary/fallback route. Folio should
parse into an internal credential source rather than populate the process
environment globally.

Each profile resolves one indivisible cohort:

1. If the profile's API-key name is present in the process environment, the
   process cohort wins. Both API key and explicitly configured gateway name are
   read only from the process environment. An empty key or missing/invalid
   gateway in that cohort fails; Folio does not borrow either value from the
   env file.
2. If the API-key name is absent from the process environment, both key and
   gateway are read only from the env file. Missing required values fail; Folio
   does not borrow a gateway from the process environment.
3. Each fallback profile resolves independently, so one fallback can use a
   process cohort while another uses the env-file cohort. Values are never
   mixed within a profile.

An empty `base_url_env` means the provider's public endpoint is intentionally
selected. A non-empty `base_url_env` is an explicit enterprise-routing
constraint: its value must exist in the chosen cohort, parse as an allowed
absolute HTTP(S) URL under the Phase A validation rules, and be passed to the
provider. Missing or invalid values fail closed before client construction:
default mode degrades with `llm_mode: skip`, while `--require-llm` fails the
command. There is no fallback to the public SDK endpoint and no logging of the
raw URL.

### Output and cache auditability

Executed, degraded, and skipped artifacts should record, under existing
`_llm_metadata`, the requested profile, resolved profile, provider, configured
model verbatim, observed response model when safely available, model-policy
version, model semantic class (`stable`, `dynamic_alias`, or `explicit_unknown`),
preflight outcome/reason, gateway class, fallback use, LLM status, and relevant
timestamps. They must not record credentials, raw endpoints, or provider error
bodies.

Stable-model cache reuse remains scoped by provider and the verbatim configured
model, preserving current invalidation behavior. The policy version and
semantic class should also be auditable. For a dynamic alias, cross-command
cache reuse is disabled unless the provider supplies an immutable resolved
model ID that Folio can safely include in both the cache identity and output
metadata. This avoids returning old analysis after an alias changes invisibly.
Within-command deduplication remains permissible. Explicit IDs never undergo
silent alias resolution.

## Source and dependency applicability

The readiness service should inspect capabilities, not merely successful
imports. `pass` means the exact source path has the required capability.

| Source / command | Text extraction | Poppler | Renderer | LLM applicability | Failure policy |
|---|---|---|---|---|---|
| PPT/PPTX via `convert` or `batch` | PPTX requires MarkItDown with its PPTX extra; legacy PPT capability must be tested for the exact extension and may use normalized-PDF text fallback if Phase A specifies it. | Required for PDF-to-image rendering (`pdftoppm`). | Required; honor configured `libreoffice`, `powerpoint`, or deterministic `auto` selection. | Applicable to slide, diagram, and optional depth analysis. | Any missing applicable local capability is fatal before target creation; optional LLM failure degrades the whole run. |
| PDF via `convert` or `batch` | `pdfplumber` capability required. | Required for images. | `skip`; PDF copy requires no Office renderer. | Applicable to slide/diagram/depth analysis. | Missing parser/Poppler is fatal; optional LLM failure degrades. |
| DOCX via `convert` or `batch` | MarkItDown DOCX conversion capability required and probed. | `skip`. | `skip`. | `not_applicable` to the current deterministic document path. | Missing DOCX capability is fatal; output records LLM skipped for document text extraction. |
| `.txt`, `.md`, `.vtt`, `.srt` transcript via `ingest` | Built-in decoding plus transcript/Markdown normalization; no MarkItDown requirement. | `skip`. | `skip`. | Applicable to interaction analysis and entity resolution. | Invalid local source/config is fatal; optional LLM failure writes one visibly degraded interaction and suppresses both LLM stages. |

This matrix follows current routing in `folio/converter.py:FolioConverter.convert`,
`folio/converter.py:FolioConverter._convert_document`,
`folio/pipeline/normalize.py:to_pdf`, `folio/pipeline/images.py:extract_with_metadata`,
`folio/pipeline/text.py:extract_structured`, and `folio/ingest.py:ingest_source`.

## Security and privacy constraints

- Never accept a secret as a CLI option or write it to config, logs, JSON,
  frontmatter, cache, exception text, shell history guidance, or analytics.
- Hidden input must remain hidden on success, validation failure, interrupt, and
  retry. Tests should assert that captured stdout/stderr contain no sentinel
  secret or distinctive substring.
- Refuse symlinked secret destinations and unsafe replacement targets. Use
  owner-only mode 0600 for `.folio.env`; do not rely on the caller's umask.
- Resolve only allowlisted names referenced by selected profiles. Do not source
  or execute env-file contents and do not copy them wholesale into `os.environ`.
- Treat process presence as authoritative even when the value is empty, so an
  attacker or misconfigured shell cannot trigger a silent cohort downgrade.
- Treat an explicit gateway environment name as a routing policy, not an
  optional hint. Missing/invalid gateway state must suppress all provider calls
  and never route publicly. Default mode emits a visible degraded artifact;
  strict mode is fatal.
- Provider probes must be bounded, text-free except for native model metadata
  operations, and must not send source content, slide images, transcript text,
  or analysis prompts.
- Remediation may name a variable but must never show its value. Endpoint
  diagnostics expose only a sanitized class/host policy result, never a full URL
  or query string.

## Acceptance outline

Phase A should turn the following into enumerated contracts and tests:

1. Packaging: built wheel metadata contains `markitdown[pptx]>=0.1`; a clean
   environment installing only the wheel creates a real PPTX with
   `python-pptx` in the fixture builder and Folio extracts expected text.
2. Dependency/renderer matrix: table-driven tests cover PPT, PPTX, PDF, DOCX,
   and transcript sources; explicit and `auto` renderer selection; Poppler;
   parser capabilities; inapplicable `skip`; and no target creation on failure.
3. Command cardinality: a six-file batch with one selected profile performs one
   bounded profile preflight. Unique fallback profiles are each checked at most
   once. Conversion, retry paths, and batch summaries reuse the same decision.
4. Circuit breaking: primary rejection, fallback rejection, missing SDK,
   missing credential, unavailable model, and optional mode each produce zero
   later analysis/provider calls across Pass 1, diagrams, Pass 2, transcript
   analysis, and entity resolution. Strict mode fails before output.
5. Provider results: Anthropic, OpenAI, and Google return structured outcomes;
   lookup/list calls are bounded; suggestions are deterministic, same-provider,
   advisory, and capped at three; the configured model sent to analysis remains
   byte-for-byte unchanged.
6. Gateway/cohort behavior: process and env-file cohorts never mix; each
   fallback resolves independently; explicit missing/empty/malformed gateway
   data fails closed; no public client is constructed after gateway failure.
7. Doctor: text and JSON derive from the same result; JSON schema `1.0`, stable
   check IDs/order/statuses, `ready`, `llm_mode`, redaction, remediation, exit
   behavior, empty directory match, and malformed config are covered.
8. Setup: hidden input, no secret flag, minimal config preservation,
   `--skip-network-check`, model validation, symlink refusal, atomic replacement,
   cleanup on interruption/failure, mode 0600, and effective gitignore coverage
   are tested without real credentials.
9. Audit/cache: executed/degraded/skipped metadata, retirement warnings, policy
   version, configured versus observed model, fallback metadata, stable-model
   invalidation, and dynamic-alias cross-run cache policy are covered.
10. Regression: full credential-free tests pass on supported Python versions,
    especially current v1.5.2 truncation escalation, rejection of partial
    truncated output, `analysis_truncated` metadata/body warnings, existing
    routing, fallback, cache, DOCX, conversion, and ingest behavior.

## Release and validation strategy

Use the existing spec-first lifecycle. Pre-A review must approve the policy
shape and close the must-resolve questions below. Phase A then defines exact
schema fields, check IDs, exit codes, timeout/list bounds, policy table, and
test anchors. Implementation should land as one v1.6.0 change because partial
release combinations are unsafe.

Validation proceeds from credential-free unit/contract tests to integration
matrices, the full suite, and an isolated wheel smoke test with a generated real
PPTX. Provider behavior should use deterministic mocks for gates; any optional
live validation uses temporary credentials under the repository's validation
rules and must never be required for the clean suite. Run Python 3.10 and 3.13
CI coverage identified by the tracker. Produce the required validation report,
session log, chat log (or documented platform exception), and prompt before
release approval. The release gate also verifies package/runtime version 1.6.0,
scope, absence of secret files, README/example/CHANGELOG alignment, and the
v1.5.2 truncation regression guard declared in the manifest.

## Risks and mitigations

- **Probe latency or provider listing restrictions.** Bound timeout, attempts,
  and list pages; probe once per unique profile; represent inconclusive results
  structurally and degrade only under optional policy.
- **Gateway API incompatibility.** A custom gateway may support analysis but
  not model listing. Distinguish `lookup_unsupported` from model rejection and
  permit a bounded non-content capability check only if Phase A establishes a
  safe provider-specific contract. Never bypass the configured gateway.
- **Latest-alias cache ambiguity.** Disable cross-command reuse unless an
  immutable observed model can be keyed and audited.
- **Credential precedence surprises.** Report the selected cohort name
  (`process` or `env_file`) without values and document that process presence
  is authoritative for the whole profile.
- **Multi-file setup atomicity.** Stage and validate before publication, order
  writes to avoid exposing an unignored secret, clean temporary files, and test
  each failure boundary. Phase A must specify recovery if a later file replace
  fails after an earlier one succeeds.
- **Severity confusion.** Keep objective reason codes stable while mapping
  optional LLM unavailability to `warn` and strict unavailability to `fail`;
  define `ready` in terms of command policy.
- **Legacy PPT ambiguity.** Do not assume the PPTX extra supports binary PPT;
  test the exact extension and specify an honest fallback or limitation.

## Rollback shape

The release should require no destructive config migration. Existing explicit
models remain untouched; new defaults apply only where a default is requested.
Removing `env_file` from config and exporting the referenced variables restores
the historical process-environment path. A v1.5.2 package rollback remains
possible, with the operational caveat that v1.5.2 will not load `.folio.env`
and does not understand the new doctor/setup flags.

If model-policy data proves incorrect, issue a policy patch that changes only
curated defaults/retirement metadata and invalidates affected default-derived
caches; never rewrite explicit profiles. If automatic preflight causes a false
negative, operators may omit strict LLM mode and receive degraded output for
provider availability or explicit-gateway configuration failures; provider
calls remain suppressed. There is no bypass for local dependency failure.
Rolling back the PPTX extra is not an acceptable long-term fix for issue #82,
but package rollback remains available during incident response.

## Open questions

### `must-resolve-pre-A`

1. Approve the exact centralized provider default table and its evidence date.
   The recommendation fixes the semantics—stable curated IDs by default,
   explicit dynamic aliases only—but Pre-A review must confirm the exact
   OpenAI and Google setup defaults and approve `claude-sonnet-4-6` as the
   Anthropic replacement before Phase A freezes contracts.
2. Decide the promised v1.6.0 behavior for legacy binary `.ppt` text. The base
   dependency requirement explicitly closes PPTX installation; Pre-A must
   choose whether PPT is guaranteed through a tested normalized-PDF text
   fallback or documented as renderer-supported with reduced text guarantees.

### `resolve-during-A`

1. Enumerate JSON check IDs, complete field schemas, CLI exit codes, deterministic
   ordering, reason codes, and the exact `llm_mode` derivation for mixed-source
   batches.
2. Set provider-specific timeout, attempt, lookup/list page-size, capability
   filtering, retirement-warning, and custom-gateway probe contracts.
3. Specify the policy-registry schema/version and the exact output/cache fields,
   including the criterion for an observed model ID to permit dynamic-alias
   cross-command cache reuse.
4. Define env-file grammar, path containment/permissions warnings, duplicate
   names, empty values, supported gateway URL schemes/host validation, and the
   exact behavior for an absent env file when no selected profile needs it.
5. Specify setup's update merge rules, routing behavior, symlink checks,
   multi-file publication/recovery order, temporary-file permissions, and
   effective gitignore detection.
6. Decide whether a custom gateway that supports inference but not native model
   lookup is `pass` with an advisory limitation or `warn`, without ever sending
   source content or falling back to a public endpoint.

### `defer`

1. Automatic model migration, config mutation from doctor, and interactive
   acceptance of a suggestion.
2. Provider-neutral `latest`, scheduled background model refresh, remote policy
   downloads, and silent alias-to-snapshot resolution.
3. OS keychain/secret-manager integrations, multiple env files, recursive env
   interpolation, and repository-wide environment loading.
4. OCR, new document formats, renderer redesign, and readiness enforcement for
   commands outside `doctor`, `convert`, `batch`, transcript `ingest`, and
   `setup llm`.
