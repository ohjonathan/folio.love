---
id: folio-latest-model-policy-v1-6-0-spec
deliverable_id: folio-latest-model-policy-v1-6-0
role: spec-author
family: gpt
version: 1.4
status: draft-for-review
---

# Spec v1.4 — Folio v1.6.0 model policy, setup, and preflight

## 1. Overview

Folio v1.6.0 closes issue #82 with one high-risk reliability boundary: a plain
install can extract PPTX text, operators can configure an LLM safely, and one
pre-output readiness decision controls whether `doctor`, `convert`, `batch`, or
transcript `ingest` runs LLM work, visibly skips it, or fails under strict mode.

The design is fail-closed for enterprise routing but graceful for optional LLM
availability. A missing or invalid explicitly configured gateway never falls
back to a provider's public endpoint. Default mode suppresses every provider
call and produces degraded, review-flagged output; `--require-llm` fails before
output. Missing source-relevant local dependencies and structurally invalid
configuration are always fatal.

Risk level is **high** because the change handles credentials, controls all
conversion/ingest provider calls, changes package dependencies, and adds a
machine-readable CLI contract. The lifecycle is operating under the user's
authorized provider-limited review exception. Its same-provider artifacts are
warning-only and do not certify strict P3; the draft PR requires maintainer
review before merge or release.

## 2. Scope

### 2.1 In scope

- [ ] Change the package/runtime version to `1.6.0` and the base dependency to
  `markitdown[pptx]>=0.1`.
- [ ] Add a centralized, dated model-policy registry. As of 2026-07-16 the
  setup defaults are Anthropic `claude-sonnet-5`, OpenAI
  `gpt-5.6-terra`, and Google `gemini-3.5-flash`.
- [ ] Preserve every explicitly configured model ID byte-for-byte. Never
  substitute a suggestion or silently resolve a dynamic alias.
- [ ] Add the public command:

  ```text
  folio doctor [SOURCE_OR_DIRECTORY] [--pattern GLOB]
               [--llm-profile PROFILE] [--require-llm] [--json]
  ```

- [ ] Add `--require-llm` to `convert`, `batch`, and transcript `ingest`.
- [ ] Run one shared preflight per CLI command after input discovery but before
  target directories, notes, caches, registries, or secret/config writes.
- [ ] Add the public command:

  ```text
  folio setup llm [--profile NAME] [--provider PROVIDER] [--model ID]
                  [--base-url URL] [--skip-network-check]
  ```

- [ ] Add top-level `env_file: .folio.env` configuration and complete
  process-or-env-file credential cohorts per selected profile.
- [ ] Replace provider warning strings with structured, bounded, sanitized
  model-preflight outcomes and at most three advisory suggestions.
- [ ] Reuse pre-created provider clients and frozen credential cohorts across
  every permitted downstream stage. After the report is frozen, a skipped
  route makes zero downstream provider calls; bounded model lookup while
  computing preflight is recorded separately.
- [ ] Make legacy `.ppt` text use the renderer-normalized PDF plus `pdfplumber`,
  with a visible reduced-fidelity limitation relative to native PPTX.
- [ ] Record model policy and preflight state in existing LLM audit metadata;
  prevent cross-run cache hits for explicitly configured dynamic aliases.
- [ ] Preserve v1.5.2's interaction truncation retry, escalation, fallback,
  `analysis_truncated`, no-partial-findings, and CLI/note behavior.

### 2.2 Out of scope

- Automatic model migration, config rewriting from doctor, or automatic
  acceptance of a suggested model.
- Provider-neutral `latest`, remote policy downloads, background policy
  refresh, or silently resolving aliases to snapshots.
- Keychain/secret-manager support, multiple env files, shell-compatible env
  execution, interpolation, or mutation of `os.environ`.
- OCR, new source formats, renderer redesign, or dependency installation.
- Automatic preflight for enrich, provenance, watch, refresh, or standalone
  library calls outside the named CLI runs.
- Changes to `.eml` correspondence analysis: email ingest remains deterministic
  and LLM-not-applicable.
- Merge, tag, PyPI publication, or issue closure in this task. The deliverable
  ends at a draft PR for maintainer review.

## 3. Dependencies

### 3.1 Required local capabilities

| Source set | Text capability | Poppler | Office renderer | LLM stage |
|---|---|---|---|---|
| `.pptx` | MarkItDown plus its PPTX extra (`python-pptx` import capability) | required | selected LibreOffice/PowerPoint renderer required | applicable |
| `.ppt` | `pdfplumber` over the normalized PDF; reduced fidelity disclosed | required | selected renderer required | applicable |
| `.pdf` | `pdfplumber` | required | skip | applicable |
| `.docx` | MarkItDown document capability | skip | skip | not applicable |
| `.txt`, `.md`, `.vtt`, `.srt` transcript | built-in decoding/normalization | skip | skip | applicable |
| `.eml` | existing correspondence parser | skip | skip | not applicable |

For a mixed batch, preflight checks the union of applicable capabilities.
Missing source-relevant local capability is fatal. Discovery of an empty batch
is an input result and performs no LLM probe.

### 3.2 Provider dependencies and bounds

The Anthropic base dependency requires `anthropic>=0.114.0`, the first SDK
release with explicit Sonnet 5 support. OpenAI and Google remain in the `llm`
extra. A configured provider whose SDK is absent is ordinary LLM
unavailability: `skip` by default or `fail` with `--require-llm`.

Each selected route profile is frozen once. Its model check uses a five-second
timeout, SDK retries disabled, at most one model-retrieve request plus one model
list request, one page only, and at most the first 20 model records. At most
three deterministic same-provider model IDs may be returned as suggestions.
Suggestions never alter the configured ID.

### 3.3 Blockers and mitigations

- Third-party review clients are blocked by tenant policy. Mitigation: the user
  explicitly authorized warning-only same-provider evidence and retained human
  PR review as the release gate; strict P3 remains false.
- Some enterprise gateways do not implement native model lookup/listing.
  Mitigation: report a structured `model_lookup_inconclusive`; default mode
  skips the primary route, strict mode fails, and no content-bearing probe or
  public fallback is permitted.
- Setup updates three files. Its concurrency envelope is
  **single-operator-crash-safe**, not multi-writer mutual exclusion. Gitignore
  is published first, config second, secret env file last. Each replacement is
  atomic; failure never publishes an unignored new secret.

## 4. Technical Design

### 4.1 Central model policy

CREATE `folio/llm/model_policy.py` as the single source for:

- policy version `2026-07-16.2`;
- provider-specific setup defaults;
- configured-model semantic class `stable`, `dynamic_alias`, or
  `explicit_unknown`;
- dated lifecycle warnings, including retired
  `claude-sonnet-4-20250514` -> effective Folio migration target
  `claude-sonnet-5`, retired
  `claude-opus-4-20250514` -> `claude-opus-4-8`, and deprecated
  `claude-opus-4-1-20250805` -> `claude-opus-4-8` ahead of its
  2026-08-05 retirement;
- deterministic advisory suggestion ranking.

`folio/config.py`, `folio/pipeline/analysis.py`, and
`folio/pipeline/diagram_extraction.py` use the centralized Anthropic default
instead of duplicating the retired ID. Explicit configured IDs remain verbatim.
Google IDs ending exactly in `-latest` are dynamic aliases only when the user
configured them. Anthropic's direct retirement table points Sonnet 4 to 4.6;
the dated Folio policy deliberately chains that hop to Anthropic's current
Sonnet 5 migration target. Exact curated dateless IDs are pinned releases, not
aliases; suffix-like private IDs are not inferred stable. Known retired or
deprecated IDs are never classified as stable and are omitted from provider
suggestions. For OpenAI, setup uses `gpt-5.6-terra`; the policy does not invent
a generic latest convention.

Anthropic Messages requests omit `temperature` only for the dated exact public
model set whose API contract rejects non-default sampling parameters. Private
gateway IDs and explicit 4.6 IDs retain the previous request shape.
Responses concatenate only visible `text` blocks in order; thinking,
redacted-thinking, and refusal blocks are never returned as analysis text.

Existing cache identities continue to include provider and configured model.
For `dynamic_alias`, conversion forces cross-run cache misses because the same
string may point to new behavior. Within-command reuse remains allowed. Audit
metadata records the policy version and semantic class.

### 4.2 Configuration and credential cohorts

MODIFY `folio/config.py` and `folio/llm/types.py`.

`FolioConfig` gains the raw top-level `env_file` value plus the actual config
path/directory. A relative env path resolves against the config directory, not
the current directory. An absent env file is harmless until a selected profile
needs a value from it.

Both `api_key_env` and non-empty `base_url_env` must match
`^[A-Za-z_][A-Za-z0-9_]*$`. Env files are parsed as inert `NAME=VALUE` records:
no execution, export syntax, interpolation, recursion, or process-environment
mutation. A full-line comment begins only when the first non-whitespace byte is
`#`. Every other nonblank line splits once at its first `=`. The name must match
the environment-name pattern exactly; the entire remainder is the literal value
with no trimming, comment removal, quote handling, escape processing, or
unquoting. Thus spaces, `#`, quotes, backslashes, and additional `=` bytes round
trip exactly. NUL and every record terminator recognized by `str.splitlines`
(CR, LF, VT, FF, FS, GS, RS, NEL, LS, and PS) are rejected by setup.
Only names referenced by the selected primary/fallback profiles are retained.
Selected duplicate names, malformed selected records, symlinked env files, and
non-regular files are rejected safely.

Each profile resolves independently as one complete cohort:

1. Presence of its API-key name in the process environment selects `process`,
   even if the value is blank. Both key and configured gateway are read only
   from the process environment.
2. Otherwise `env_file` is selected. Both values are read only from that file.
3. A blank/missing key is unavailable. A non-empty `base_url_env` requires a
   present, valid value in the same cohort. Values are never borrowed across
   cohorts.
4. An empty `base_url_env` intentionally selects the provider public endpoint.

Resolved credentials are frozen, secret fields use `repr=False`, and they are
never serialized. A configured gateway URL must be absolute HTTP(S), contain a
hostname and valid port, and contain no userinfo, query, fragment, NUL, or
control characters. Internal HTTP gateways remain valid. Errors may name the
environment variable and safe reason code, never the URL or secret.

### 4.3 Structured provider preflight

MODIFY `folio/llm/types.py`, `folio/llm/providers.py`,
`folio/llm/registry.py`, and `folio/llm/__init__.py`.

Provider adapters return `ProviderPreflightResult` rather than `str | None`.
The provider-neutral outcome enum is `available`, `unavailable`, or
`inconclusive`; fields include safe reason code, configured model verbatim,
probe method, bounded call/record counts, at most three suggestions, and policy
warnings. Raw exception bodies, headers, endpoints, credentials, and response
payloads are excluded.

`ProviderConfigurationError` uses the safe codes `missing_api_key`,
`missing_base_url`, and `invalid_base_url`. Explicit gateway validation happens
before SDK construction. There is no SDK-default/public fallback after a
gateway error.

Anthropic uses model retrieve then bounded list where supported. OpenAI uses a
timeout-scoped retrieve and one list response, processing only 20 records.
Google uses `models.get(model=...)` then a first-page list with page size 20.
No preflight sends source text, images, transcripts, analysis instructions, or
a one-token inference request.

### 4.4 Command-scoped preflight service

CREATE `folio/preflight.py`. It owns immutable `PreflightCheck`,
`PreflightReport`, `PreparedLLMProfile`, and `PreparedLLMRoute` values.
Prepared clients/credentials are excluded from `repr` and the explicit JSON
serializer.

Every report emits all checks below in deterministic order. Inapplicable checks
remain present with status `skip`, an explicit safe reason, empty suggestions,
and any applicable remediation. This makes the array shape stable across
no-source doctor, transcript, DOCX, deck, mixed batch, skip, and fail reports.

| Check ID | Purpose |
|---|---|
| `config.structure` | config parsed and route references are valid |
| `source.selection` | source/file/directory pattern resolved to supported inputs |
| `extract.pptx` | MarkItDown PPTX capability |
| `extract.pdf` | `pdfplumber` capability, including `.ppt` normalized fallback |
| `extract.docx` | MarkItDown document capability |
| `dependency.poppler` | `pdftoppm` is available |
| `renderer.office` | configured LibreOffice/PowerPoint choice is available |
| `llm.credentials` | selected primary cohort is complete |
| `llm.gateway` | explicit routing is valid and fail-closed |
| `llm.model` | primary configured model is available/inconclusive/unavailable |
| `llm.fallbacks` | fallback profiles checked once and usable subset frozen |
| `model.policy` | stable/dynamic/deprecated/retired lifecycle notices |

Each serialized check record always contains exactly `id`, `status`, `code`,
`message`, `remediations`, and `suggestions`; the last two are arrays and may be
empty. Each remediation always contains exactly `code` and `message`. Each
check status is exactly `pass`, `warn`, `fail`, or `skip`. The command
decision is exactly `run`, `skip`, or `fail`:

- local dependency, source selection, or structural config failure -> `fail`;
- LLM-not-applicable -> `skip`, ready true, even with `--require-llm`;
- primary credentials/gateway/model unavailable or inconclusive -> `skip`,
  ready true by default; `fail`, ready false under `--require-llm`;
- available primary -> `run`; an unavailable fallback is removed from the
  prepared route with a warning and can never be called later;
- bounded client construction and model retrieve/list calls may occur while
  computing the report. After the report is frozen, `skip` and `fail` permit
  zero new client construction and zero analysis, entity, diagram, depth, or
  fallback calls.

`ready` means the command can proceed under the requested strictness; it does
not claim that LLM analysis is available. `llm_mode` is authoritative for
whether the command will run, skip, or fail the LLM stage.

A six-file batch invokes the service once. Each unique selected route profile
is probed at most once; retries reuse the same report and prepared route.

`PreflightReport.to_dict()` has the stable public envelope keys
`schema_version`, `ready`, `degraded`, `llm_mode`, and `checks`; `degraded` is
true only when applicable LLM work is skipped under graceful default policy,
and `checks` always contains
all twelve records in the fixed order above. One representative check record,
excerpted from that mandatory array, is:

```json
{
  "id": "llm.model",
  "status": "warn",
  "code": "model_unavailable",
  "message": "Configured model is unavailable; LLM analysis will be skipped.",
  "remediations": [
    {"code": "review_model", "message": "Review the configured model ID."}
  ],
  "suggestions": ["provider-model-id"]
}
```

Stable command reason codes are: `ok`, `not_applicable`, `config_invalid`,
`source_missing`, `source_unsupported`, `source_empty`, `dependency_missing`,
`renderer_missing`, `sdk_missing`, `credential_missing`, `gateway_missing`,
`gateway_invalid`, `model_unavailable`, `model_lookup_inconclusive`,
`fallback_disabled`, `model_deprecated`, `model_retired`, and `dynamic_alias`.

### 4.5 CLI orchestration and doctor

MODIFY `folio/cli.py` so config errors are captured for `doctor --json` and
`setup llm`; other commands still fail normally on structural config errors.
The group retains the requested config path even when no file exists.

Doctor discovers a directory with `--pattern` before preflight. With no source,
it reports installation-wide PPTX/PDF/renderer capability plus the selected
profile. Text and JSON are renderings of the same report. JSON mode writes only
the envelope to stdout. Exit status is 0 when `ready` is true and 1 otherwise.

`convert`, `batch`, and transcript `ingest` run preflight before constructing
the output pipeline and pass the same report through. Optional LLM skip is
printed once per command. Batch performs discovery; per-entry filtering for
missing, dangling, non-file, stat-failed, and unsupported matches; empty-file
filtering; and content-hash de-duplication first, then one preflight over the
survivors. Its PowerPoint retry uses the identical report. DOCX and `.eml`
remain LLM-not-applicable; strict mode does not invent an LLM stage. This
automatic-preflight guarantee is a CLI contract for these named commands.
Existing direct Python API calls retain their historical behavior unless the
caller explicitly supplies a report.

Human output always includes the words `PASS`, `WARN`, `FAIL`, or `SKIP`;
color and glyphs may supplement but never replace the status word. The exact
high-impact copy is:

| Situation | Required human-facing copy |
|---|---|
| strict LLM rejection | `LLM readiness is required, but the configured route is unavailable. No output was created.` |
| degraded conversion/batch/ingest | `LLM analysis was skipped. Source capture continues, and the saved output is flagged for review.` |
| setup success | `LLM profile NAME configured. Run folio doctor --llm-profile NAME before converting content.` |
| setup partial publication | `Setup could not finish. The following paths changed: PATHS. No secret value is shown. Correct the reported problem and rerun folio setup llm.` |
| legacy `.ppt` | `Legacy .ppt text is extracted from a rendered PDF and may have lower fidelity than native .pptx extraction.` |

No-source doctor labels each installation-wide check with the workflows it can
affect and recommends rerunning `folio doctor SOURCE_OR_DIRECTORY` for an exact
source-specific decision.

### 4.6 Conversion and ingest enforcement

MODIFY `folio/converter.py`, `folio/ingest.py`,
`folio/pipeline/interaction_analysis.py`,
`folio/pipeline/entity_resolution.py`,
`folio/pipeline/normalize.py`, and `folio/pipeline/text.py`.

The converter rejects a `fail` report before target creation. With `run`, it
passes the prepared primary/fallback clients to Pass 1, diagram analysis, and
Pass 2; those stages never recreate the clients. With `skip`, it still performs
deterministic normalization, image/text extraction, and note assembly, but
creates pending analyses, runs no LLM/diagram/depth calls, writes no analysis
cache, records `_llm_metadata.convert.status: skipped`, and produces an
`analysis_unavailable` flagged note with no partial findings. Legacy `.ppt`
passes the normalized PDF to `pdfplumber` text extraction.

The ingest path rejects `fail` before output-directory creation. With `run`,
single/chunk/reduce and entity soft-match calls reuse prepared clients. With
`skip`, it uses the existing degraded analysis shape, preserves deterministic
speaker analytics, bypasses both interaction analysis and entity-resolution
LLM entry points, records the safe preflight reason, and writes a flagged
`analysis_unavailable` note. Runtime truncation after successful preflight
continues to use `analysis_truncated`; it is never relabeled as preflight skip.

Normalize exposes a read-only renderer capability function; it must not create
the PowerPoint staging directory or launch an application. Text extraction
exposes strict PPTX/DOCX capability seams for doctor while keeping the existing
best-effort runtime wrappers.

### 4.7 Safe interactive setup

CREATE `folio/setup.py` and MODIFY `.gitignore`, `folio.example.yaml`,
`README.md`, and `CHANGELOG.md`.

Setup performs profile-only provider/model validation through the same model
policy, credential, URL, and provider-adapter primitives used by command
preflight. It does not invoke the source/dependency command-preflight service
and never requires Poppler, an Office renderer, or a document extractor.

Profile selection is deterministic. An explicit `--profile NAME` selects that
exact name. When omitted, setup selects `routing.default.primary` when it names
an existing profile, otherwise an existing profile named `default`, otherwise
the new profile name `default`. Structurally invalid route references remain
configuration errors; setup does not silently repair or redirect them.

Setup chooses an existing profile's provider/model when present, otherwise the
provider option or Anthropic plus the default from the dated policy registry.
It validates profile/provider/model/base URL in memory, prompts for the API key
through Click hidden input, and offers no API-key option. NUL and every env
record terminator accepted by the reader are rejected in secret/URL input and
again at the env upsert boundary. Unless skipped, the model preflight must be
`available`.

Option and merge behavior is deterministic:

| Profile state | Provider option | Model option | Base-URL option | Routing effect |
|---|---|---|---|---|
| missing | supplied or Anthropic default | supplied or selected provider's policy default | supplied -> provider default `*_BASE_URL`; omitted -> public (`base_url_env: ""`) | if no `routing.default`, create it with this profile; otherwise do not reroute |
| existing, provider unchanged | omitted or same provider | supplied -> replace; omitted -> preserve | supplied -> set/update; omitted -> preserve existing gateway selection/value | preserve all routes |
| existing, provider changed | supplied different provider | supplied or new provider's policy default | supplied -> set new provider gateway; omitted -> public and clear the profile's `base_url_env` | preserve all routes |

Changing provider also resets the profile's API-key environment name to that
provider's default. Setup never deletes old env-file assignments because another
profile may reference them. When a newly added profile is not routed, success
copy tells the operator to use `--llm-profile NAME` or edit routing explicitly.

Setup refuses existing or dangling symlink destinations for `folio.yaml`,
`.folio.env`, and `.gitignore`. It preserves unrelated YAML keys, profiles,
routes, env assignments, and gitignore rules. It creates/updates one profile,
ensures a default route exists, sets `env_file: .folio.env`, and stores only
environment-variable names in YAML. A supplied gateway value is written under
the provider's `*_BASE_URL` name in the env file.

The updater recognizes the reader's complete record-terminator set, so replacing
a selected assignment cannot graft a stale tail onto the new value. It may
collapse only duplicate selected assignments separated exclusively by extended
non-CR/LF terminators—the exact corruption shape admitted by the former writer.
Ordinary duplicate records remain fatal and unrelated records are preserved.

Gitignore enforcement is semantic, not a textual substring check. Setup ensures
the final effective rule for the config-directory secret is anchored
`/.folio.env`; if a later negation currently re-includes the file, setup appends
the anchored ignore rule after it. In a Git worktree it verifies the published
rule using Git's ignore engine before any secret replace. If effective ignore
cannot be established, setup aborts before writing `.folio.env`.

Ignore rules cannot protect a path already present in Git's index. Before the
hidden secret prompt or any publication, setup checks the repository index for
the destination, including intent-to-add entries. If `.folio.env` is indexed,
setup aborts with safe instructions to remove it from tracking first; setup
never runs an automatic untrack operation. This index check and the later
effective-ignore check use Git directly without a shell and never inspect or
print file contents.

Publication order is `.gitignore`, `folio.yaml`, `.folio.env`. Writes use a
same-directory exclusive temporary file, flush/fsync, `os.replace`, cleanup on
failure, and directory fsync where supported. The env temp and final file are
explicitly mode 0600 on create and update. The implementation guarantees
single-operator crash safety only. If a later replace fails after an earlier
non-secret replace, the error names only the changed destination paths and says
to rerun setup; it never includes values. A failed secret replace leaves the
previous env file intact and removes every temp file.

### 4.8 Packaging and audit documentation

MODIFY `pyproject.toml` and `folio/__init__.py`; require both
`markitdown[pptx]>=0.1` and `anthropic>=0.114.0`; CREATE
`tests/validation/verify_v1_6_plain_install_pptx.sh`. The smoke script builds to
a temporary directory, creates a fresh virtual environment, installs only the
wheel, runs outside the repository with `PYTHONPATH` cleared, creates a real
PPTX with the transitive `python-pptx`, and asserts Folio extracts known text.

Every validation tier writes the required report, chronological session log,
chat-log export or platform-exception decision record, and prompt under
`docs/validation/`. No live credentials are required. If used, they may exist
only transiently in ignored `tests/validation/.env` and must be deleted at once.

## 5. Open Questions

All questions are resolved for Phase B:

| Question | Options | Decision | Status |
|---|---|---|---|
| Primary lookup unsupported by an enterprise gateway | inference probe; optimistic run; conservative skip | conservative `skip`/strict `fail`; never send content | resolved |
| Broken fallback with available primary | skip entire route; silently retain; disable with warning | run primary, disable that fallback, make it uncallable | resolved |
| `.ppt` text | native MarkItDown; no text; normalized-PDF fallback | normalized PDF + `pdfplumber`, reduced-fidelity disclosure | resolved |
| No-source doctor scope | config only; installation capability | installation-wide PPTX/PDF/renderer plus selected profile | resolved |
| Strict flag on LLM-not-applicable source | fail; skip | `skip` with `not_applicable`, ready true | resolved |
| Dynamic alias cache | normal reuse; observed-ID reuse; no cross-run reuse | no cross-run reuse in v1.6.0 | resolved |
| Multi-file setup atomicity | transaction journal; ordered atomic replaces | gitignore-first ordered atomic replaces; single-operator crash-safe | resolved |

## 6. Test Strategy

### 6.1 Unit and contract tests

- `tests/test_model_policy.py`: provider defaults, Anthropic retirement,
  effective current migration targets, exact stable IDs, explicit-ID
  preservation, Google dynamic aliases, policy version, advisory suggestions,
  and no substitution.
- `tests/test_config.py`: relative env path, selected-name loading, env-name
  validation, symlink/non-regular refusal, inert grammar, no environment
  mutation, presence-based complete cohorts, independent fallbacks, complete
  record-terminator semantics, and a representative v1.5 configuration load.
- `tests/test_llm_providers.py`: structured outcomes for all providers; five
  second/no-retry bounds; one retrieve/list and 20-record cap; <=3 suggestions;
  valid custom HTTP(S); missing/blank/unsafe gateway failure before SDK
  construction; sanitized errors/repr; exact model preservation; and
  request-shape compatibility for current Anthropic models.
- `tests/test_preflight.py`: source matrix, stable check order/status/reasons,
  `run|skip|fail`, optional/strict mapping, prepared route redaction, disabled
  fallbacks, no-source behavior, and zero provider calls after rejection.
- `tests/test_normalize.py` and `tests/test_text_extraction.py`: non-mutating
  renderer inspection, strict PPTX/DOCX capability, and `.ppt` normalized-PDF
  extraction.
- `tests/test_cli_setup.py`: hidden secret, absent key option, semantic
  preservation, validate-before-write, skip-network path, symlink refusal,
  gitignore-first behavior, tracked and intent-to-add env refusal, late
  gitignore-negation repair, atomic failure cleanup, idempotence, 0600 create
  and update, deterministic omitted-profile selection, and no secret in
  output/errors/repr; complete terminator rejection and legacy-tail repair. A
  sentinel integration case writes values containing
  spaces, `#`, quotes, backslashes, and additional `=` through setup, then
  loads them through the config/cohort resolver and compares exact bytes.
- `tests/test_packaging.py`: version and exact PPTX/Anthropic base dependency
  metadata.

### 6.2 Integration tests

- `tests/test_cli_doctor.py`: no-source/file/directory pattern, empty match,
  text/JSON parity, stable 1.0 envelope, invalid config in JSON, redaction, and
  exit statuses.
- `tests/test_cli_batch.py`: six files invoke preflight once; each route profile
  probes at most once; retry reuses the report; empty/duplicate-only batches do
  not probe; local failure creates no output; optional skip creates six
  degraded outputs and zero analysis calls.
- `tests/test_pipeline_integration.py`: PDF-only batch behavior isolates command
  preflight so the unit contract does not depend on host Poppler installation.
- `tests/test_converter_integration.py`: fail before output; skip executes no
  Pass 1/diagram/Pass 2 calls or caches; flagged degraded note and metadata;
  run reuses prepared clients; dynamic alias misses cache.
- `tests/test_cli_ingest.py` and `tests/test_ingest_integration.py`: strict
  failure creates no output; skip retains speaker analytics but calls neither
  interaction analysis nor entity LLM resolution; metadata and body warning;
  `.eml` remains not applicable.
- Existing cache, frontmatter, diagram, routing, DOCX, and interaction tests
  remain green. The full v1.5.2 truncation suite covers single/chunk/reduce,
  parseable-truncated rejection, retry/fallback, exhaustion, and ordinary
  unavailable paths.

### 6.3 Packaging and CI

- Run the focused manifest suite and the complete credential-free `tests/`
  suite.
- Run `tests/validation/verify_v1_6_plain_install_pptx.sh`.
- GitHub Actions must remain green on Python 3.10 and 3.13. The existing matrix
  already contains both versions; no workflow edit is required.
- Run manifest conformance, changed-path scope, secret absence, diff checks,
  and expected lifecycle-incomplete verification. Do not describe the latter
  as strict closure.

### 6.4 Observable acceptance criteria

1. A plain wheel install extracts known text from a generated real PPTX.
2. Doctor returns the documented stable JSON envelope and never exposes a
   credential, raw gateway URL, provider body, or response header.
3. A six-file batch performs one command preflight and does not repeat a model
   probe per file.
4. After primary model/gateway rejection, no slide, diagram, depth, transcript,
   entity, or fallback provider request occurs.
5. Default LLM unavailability writes visibly degraded, flagged output and exits
   successfully; strict mode exits 1 before any output.
6. An explicitly configured gateway can never fall back to a public endpoint.
7. Setup accepts the key only through hidden input, writes an ignored mode-0600
   env file atomically, and leaves existing unrelated configuration intact.
8. Explicit configured models remain exactly unchanged in requests, metadata,
   diagnostics, and config; suggestions are advisory only.
9. Existing truncation behavior rejects all truncated output and saves no
   partial findings.

## 7. Migration / Compatibility

Existing profile-based and legacy flat configs continue to load. Missing-model
defaults become provider-aware and use the dated policy table; explicit models,
including retired IDs, are not rewritten. A retired explicit model receives a
warning and may fail preflight according to provider availability.

`env_file` is opt-in except when setup creates it. Existing process-only users
retain process behavior. The new presence-based cohort rule intentionally
rejects a process API key paired only with an env-file gateway; this is a
security correction. Existing example `base_url_env` entries become comments
so copying the example does not accidentally require a gateway.

The v1.5 example shipped those `base_url_env` fields uncommented while calling
the gateway URL optional. For an upgraded copied config, a non-empty
`base_url_env` is required-if-present: set the named URL in the same credential
cohort to retain gateway routing, or remove/comment the field to intentionally
use the provider public endpoint. Default mode then follows the frozen
graceful-degradation rule (`skip`, ready true); `--require-llm` makes the same
route failure fatal. Neither mode may construct a provider client or fall back
publicly after gateway rejection.

Provider preflight's internal return type changes from strings to structured
results; it is not a documented public API. Existing direct library callers
without a command report retain historical process-environment execution. The
named CLI commands are the enforced v1.6.0 surface.

Rollback to v1.5.2 is package-level. It will ignore `env_file` and the new CLI
flags but does not require destructive config migration. Removing `env_file`
and exporting referenced values restores process-only operation. Do not roll
back by weakening explicit-gateway validation or removing the PPTX extra.

## 8. Risk Assessment

| Risk | Severity | Mitigation / signal |
|---|---|---|
| secret or gateway leakage | critical | allowlist serializer, repr exclusions, fixed safe errors, sentinel tests |
| enterprise credential reaches public API | critical | complete cohorts and gateway validation before SDK construction; zero-call tests |
| provider rejection still triggers downstream calls | high | immutable command report/prepared route and call-count integration tests |
| doctor and execution disagree | high | same service/result and report passed through command |
| setup leaves an exposed or partial secret | high | gitignore first, same-dir atomic 0600 replace, cleanup/failure tests |
| provider lookup latency/pagination | medium | 5s, no retries, one retrieve/list/page, 20 records |
| dynamic alias returns stale cache | medium | forced cross-run miss plus audit class |
| `.ppt` extraction fidelity is overstated | medium | normalized-PDF path and explicit warning/docs |
| package extra changes dependency resolution | medium | clean-wheel smoke on supported Python CI |
| broad release regresses truncation | high | focused v1.5.2 regression guard plus full suite |

Operational monitoring is CLI-visible check status/reason, degraded review
flags, `_llm_metadata` policy/preflight fields, batch probe counts in tests, and
CI/package smoke results. No analytics or secret-bearing telemetry is added.

## 9. Exclusion List

Do not touch `.env`, `.folio.env`, `tests/validation/.env`, `dist/`, framework
internals, unrelated docs/specs, or historical validation records. Temporary
secret files must not be created during credential-free validation.

Do not add an API-key command option; call shell `source`; populate
`os.environ`; log raw exception bodies or URLs; follow env-file symlinks;
auto-install dependencies; send content-bearing preflight prompts; auto-select
suggested models; treat Anthropic 4.6 IDs as evergreen; or make optional LLM
failure fatal.

Do not merge, tag, publish to PyPI, or close #82 before maintainer review of the
draft PR. Do not claim strict P3 or external-provider diversity.

## 10. Diagrams

### 10.1 Architecture / Component Diagram

```text
EXTERNAL: process env ─┐
                      ├──> [Config + credential cohort resolver]
EXTERNAL: .folio.env ─┘                  │
                                         v
EXTERNAL: provider model APIs <── [Provider adapters + model policy]
             │                           │ structured result + prepared clients
             │                           v
             │ [CLI doctor/convert/batch/ingest] -> [Command preflight service]
             │                                           │
             │                                           ├── fail -> no output
             │                                           ├── skip -> circuit breaker
             │                                           └── run  -> prepared route
             │                                                                │
             │                                                    ┌───────────┴──────────┐
             │                                                    v                      v
             │                                           [Converter pipeline]   [Ingest pipeline]
             │                                             │ output/cache          │ note/entities
             │                                              └──────────┬───────────┘
             │                                                         v
             │                                            [Frontmatter + review metadata]
             │
             └── [CLI setup llm] -> [Profile-only validation]
                                        │ no source/local dependency checks
                                        v
                               [setup atomic publisher]
                                 ├─ .gitignore
                                 ├─ folio.yaml
                                 └─ .folio.env (0600)

EXTERNAL local capabilities: MarkItDown[pptx], python-pptx, pdfplumber,
Poppler, LibreOffice/PowerPoint. They are inspected by preflight and consumed
only by the applicable pipeline.
```

Every component above is specified in §§4.1–4.8. External dependencies are
explicitly labeled and all data-flow arrows show direction.

### 10.2 Command State Machine

```text
START
  |
  v
discover input + parse config
  | structural/input failure
  +-------------------------------> FAIL (exit 1, no output)
  |
  v
check source-relevant local capabilities
  | missing dependency/renderer
  +-------------------------------> FAIL (exit 1, no output)
  |
  v
resolve one credential cohort per selected profile
  | primary credential/gateway/model unavailable or inconclusive
  +---- default -------------------> SKIP (ready; after report freeze,
  |                                     zero downstream provider calls)
  |                                     |
  |                                     v
  |                              deterministic conversion/ingest
  |                                     |
  |                                     v
  |                              DEGRADED OUTPUT (flagged)
  |
  +---- --require-llm ------------> FAIL (exit 1, no output)
  |
  v
RUN (prepared primary + usable fallbacks)
  |
  +---- runtime truncated --------> retry doubled budget (cap 32768)
  |                                     |
  |                              still truncated -> next prepared fallback
  |                                     |
  |                              exhausted -> TRUNCATED OUTPUT (flagged,
  |                                           no partial findings)
  |
  +---- runtime ordinary failure -> existing retry/fallback policy
  |
  v
EXECUTED OUTPUT + audit metadata
```

## 11. Contract enumeration checklist

| Enum table (§ref) | Enum value | Implementation anchor | Anchor type |
|---|---|---|---|
| §4.3 provider outcome | `available` | `ProviderPreflightResult.outcome` | schema-field |
| §4.3 provider outcome | `unavailable` | `ProviderPreflightResult.outcome` | schema-field |
| §4.3 provider outcome | `inconclusive` | `ProviderPreflightResult.outcome` | schema-field |
| §4.4 check status | `pass` | `PreflightCheck.status` | schema-field |
| §4.4 check status | `warn` | `PreflightCheck.status` | schema-field |
| §4.4 check status | `fail` | `PreflightCheck.status` | schema-field |
| §4.4 check status | `skip` | `PreflightCheck.status` | schema-field |
| §4.4 LLM mode | `run` | `PreflightReport.llm_mode` | schema-field |
| §4.4 LLM mode | `skip` | `PreflightReport.llm_mode` | schema-field |
| §4.4 LLM mode | `fail` | `PreflightReport.llm_mode` | schema-field |
| §4.1 semantic class | `stable` | `classify_model` | function |
| §4.1 semantic class | `dynamic_alias` | `classify_model` | function |
| §4.1 semantic class | `explicit_unknown` | `classify_model` | function |
| §4.2 credential source | `process` | `resolve_profile_credentials` | function |
| §4.2 credential source | `env_file` | `resolve_profile_credentials` | function |
| §4.5 CLI flag | `--pattern` | `doctor` | cli-flag |
| §4.5 CLI flag | `--llm-profile` | `doctor`, `convert`, `batch`, `ingest` | cli-flag |
| §4.5 CLI flag | `--require-llm` | `doctor`, `convert`, `batch`, `ingest` | cli-flag |
| §4.5 CLI flag | `--json` | `doctor` | cli-flag |
| §4.7 CLI option | `--profile` | `setup_llm` | cli-flag |
| §4.7 CLI option | `--provider` | `setup_llm` | cli-flag |
| §4.7 CLI option | `--model` | `setup_llm` | cli-flag |
| §4.7 CLI option | `--base-url` | `setup_llm` | cli-flag |
| §4.7 CLI option | `--skip-network-check` | `setup_llm` | cli-flag |
| §4.4 check ID | `config.structure` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `source.selection` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `extract.pptx` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `extract.pdf` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `extract.docx` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `dependency.poppler` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `renderer.office` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `llm.credentials` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `llm.gateway` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `llm.model` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `llm.fallbacks` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 check ID | `model.policy` | `PreflightCheck.id`; `test_check_id_contract` | schema-field + test |
| §4.4 reason code | `ok` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `not_applicable` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `config_invalid` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `source_missing` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `source_unsupported` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `source_empty` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `dependency_missing` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `renderer_missing` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `sdk_missing` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `credential_missing` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `gateway_missing` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `gateway_invalid` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `model_unavailable` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `model_lookup_inconclusive` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `fallback_disabled` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `model_deprecated` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `model_retired` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §4.4 reason code | `dynamic_alias` | `PreflightCheck.code`; `test_reason_code_contract` | schema-field + test |
| §3.1 source row | `.pptx` | `test_source_dependency_matrix` | test |
| §3.1 source row | `.ppt` | `test_source_dependency_matrix` | test |
| §3.1 source row | `.pdf` | `test_source_dependency_matrix` | test |
| §3.1 source row | `.docx` | `test_source_dependency_matrix` | test |
| §3.1 source row | `.txt`, `.md`, `.vtt`, `.srt` transcript | `test_source_dependency_matrix` | test |
| §3.1 source row | `.eml` | `test_source_dependency_matrix` | test |

## 12. Helper-divergence disclosure

| Helper (path / signature) | Existing consumer shape | New consumer need | Disposition | Rationale |
|---|---|---|---|---|
| `folio.pipeline.normalize._select_renderer(preference)` | private selection used by conversion | public, non-mutating readiness inspection | **Extend** | expose a safe wrapper; retain one selection policy |
| `folio.pipeline.text.extract_structured(path)` | best-effort, swallows extraction errors | strict doctor/capability result | **Extend** | add strict public seams; keep runtime wrapper compatibility |
| `AnalysisProvider.create_client(env names)` | reads process environment per stage | frozen process/env-file credentials reused per command | **Extend** | optional resolved-credential argument preserves old callers |
| `AnalysisProvider.preflight(...) -> str | None` | warning string and optional inference probe | structured bounded model result | **Replace internal contract** | not public; required for safe JSON and circuit breaking |
| `analyze_slides(..., provider_client=...)` family | already accepts prepared clients | pass one command-scoped prepared route | **Extend existing seam** | avoids parallel orchestration and credential re-resolution |
| interaction/entity fallback helpers | recreate clients from env names | reuse prepared clients across chunks/reduce/soft-match | **Extend** | needed for env-file cohorts and zero-call guarantee |
| converter/ingest public functions | run pipelines directly | enforce an optional command report from CLI | **Extend** | named CLI commands own automatic preflight; direct callers retain compatibility |
| existing atomic note writers | fixed `.tmp` path, ordinary note output | security-sensitive setup files and 0600 env | **Diverge (own helper in `folio/setup.py`)** | setup needs exclusive same-dir temp, permissions, fsync, and symlink refusal |

## A.5 self-review

- **No unresolved markers:** static inspection; every section and question is
  complete.
- **Implementable by a mid-level engineer:** static inspection; §4 names every
  component, file action, contract, security boundary, and failure behavior.
- **Diagrams complete and aligned:** static inspection; both diagrams include
  every component and the fail/skip/run plus runtime truncation paths described
  in prose.
- **Open questions resolved:** static inspection; all §5 rows have a selected
  decision and `resolved` status.
- **Paths honest and risk rating defensible:** orchestrator-preflight plus static
  inspection; CREATE paths are marked, existing helpers were inspected, and
  critical credential/routing risks are rated explicitly.

Evidence is provider-limited and warning-only. This self-review does not claim
external-family diversity or strict-P3 completion.
