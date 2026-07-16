---
id: folio_latest_model_policy_v1_6_0_external_provider_blockage
deliverable_id: folio-latest-model-policy-v1-6-0
type: lifecycle-evidence
status: active
observed: 2026-07-15T17:10:00-07:00
---

# External provider blockage evidence

The v1.6.0 lifecycle attempted to activate the declared non-OpenAI author and
review families before Pre-A:

1. The local Claude Code CLI exited 1 before reading the proposal prompt with
   `Not logged in · Please run /login`.
2. The configured model client advertised Claude Opus 4.6, Claude Sonnet 4.6,
   Gemini, and GPT-OSS routes. An attempted sandboxed, accept-edits Claude Opus
   authoring dispatch was rejected by the execution policy because repository
   prompts and workspace files would be transmitted to a third-party service.
3. The user then explicitly approved external model use after being informed
   of that transmission risk and required a PR for human review.
4. The same sandboxed dispatch was retried once. The tenant policy rejected it
   again and stated that third-party repository transmission is denied even
   with explicit user approval. The policy also prohibited workaround or
   indirect execution.

No prompt or repository file was delivered to Anthropic, Google, or GLM by the
blocked commands. No credential file was read. The lifecycle therefore uses
same-provider isolated Codex/GPT sessions as warning-only fallback evidence and
does not claim strict-P3 certification. The draft PR and the user's review are
the required human gate. Re-adjudication is possible if tenant policy later
permits the external families.
