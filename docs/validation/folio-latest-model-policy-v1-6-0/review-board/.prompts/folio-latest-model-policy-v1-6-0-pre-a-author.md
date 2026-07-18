# Worker handoff — Pre-A proposal source

You are a separate Codex authoring session for the Folio deliverable
`folio-latest-model-policy-v1-6-0` in
`/Users/jonathanoh/Developer/folio.love`.

Read these sources before writing:

- `AGENTS.md`
- `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml`
- `docs/trackers/folio-latest-model-policy-v1-6-0.md`
- `docs/validation/folio-latest-model-policy-v1-6-0/implementation_orchestrator_prompt.md`
- `folio/config.py`
- `folio/llm/types.py`
- `folio/llm/providers.py`
- `folio/converter.py`
- `folio/ingest.py`
- the relevant `convert`, `batch`, and `ingest` command sections of
  `folio/cli.py`

The user-approved direction is one v1.6.0 release that closes GitHub issue
#82 with all of the following in one design:

1. Change the base dependency to `markitdown[pptx]>=0.1` so a plain install
   includes PPTX extraction.
2. Add `folio doctor [SOURCE_OR_DIRECTORY] [--pattern GLOB]
   [--llm-profile PROFILE] [--require-llm] [--json]`. It checks config,
   source-relevant extraction dependencies, Poppler, the selected renderer,
   credentials, gateway URL, and configured model before output exists.
3. Return `pass|warn|fail|skip` checks in a stable JSON `1.0` envelope with
   `ready`, `llm_mode`, and sanitized remediation records.
4. Reuse the same service once per `convert`, `batch`, or `ingest` run.
   Missing local dependencies are fatal. Optional LLM unavailability becomes
   visible degraded output, suppresses every later provider call, and exits
   successfully; `--require-llm` makes it fatal.
5. Replace warning strings with structured provider-preflight results.
   Anthropic, OpenAI, and Google perform bounded lookup/listing and offer at
   most three advisory model IDs. Never substitute the configured model.
6. Fail closed when an explicitly configured gateway environment name is
   missing or invalid; never route an enterprise credential to a public
   endpoint as fallback.
7. Add `folio setup llm [--profile NAME] [--provider PROVIDER] [--model ID]
   [--base-url URL] [--skip-network-check]`. It creates or updates a minimal
   config, uses hidden secret input, validates the model, atomically writes a
   mode-0600 `.folio.env`, ensures gitignore coverage, refuses symlinks, and
   exposes no plaintext secret option.
8. Add top-level `env_file: .folio.env`. Load only environment names referenced
   by profiles. Resolve each profile from one credential cohort: if its API key
   exists in the process environment, both key and gateway come only from the
   process environment; otherwise both come only from the env file. Resolve
   fallbacks independently.
9. Keep graceful non-LLM conversion as default, strict availability opt-in,
   and all explicitly configured model IDs verbatim.
10. Centralize the active default model policy. Account for the retired dated
    Anthropic default, provider-specific stable/latest semantics, retirement
    warnings, cache/audit metadata, and no silent alias resolution.
11. Validate dependency/renderer matrices, one probe per six-file batch, zero
    analysis calls after rejection, suggestions, fail-closed gateways, JSON,
    hidden input, atomic/symlink/mode/gitignore behavior, a clean wheel install,
    and a generated real PPTX. Preserve the existing v1.5.2 truncation paths.

Write only this artifact:

`docs/validation/folio-latest-model-policy-v1-6-0/pre_a_proposal.md`

Do not edit runtime code, tests, the manifest, tracker, or any other file. Do
not commit. This is a product/architecture proposal, not the Phase A detailed
spec. It must include:

- YAML frontmatter with a stable id, deliverable id, phase `-A.source`, role
  `proposal-author`, family `codex`, and status `proposed`.
- Problem and evidence.
- Goals and explicit non-goals.
- Options considered, including stable pinned defaults, provider-specific
  explicit latest aliases, latest-by-default, and a warning-only doctor.
- A clear recommendation and why these surfaces belong in one design.
- High-level behavior for doctor, automatic preflight, degraded conversion,
  setup, env-file cohorts, gateway validation, model suggestions/policy, and
  output/cache auditability.
- Source/dependency applicability matrix for PPT/PPTX, PDF, DOCX, and
  transcript ingest.
- Security and privacy constraints.
- Acceptance outline and release/validation strategy.
- Risks, rollback shape, and open questions classified as
  `must-resolve-pre-A`, `resolve-during-A`, or `defer`.

Use direct repository evidence with file/symbol locators. Current provider
facts may cite only the primary URLs already listed in the manifest. Keep the
proposal implementation-neutral enough for independent review, but decisive
enough to author a complete Phase A spec if approved.

At completion, report the path written and a one-sentence summary. Do not
claim any tests or network checks you did not run.
