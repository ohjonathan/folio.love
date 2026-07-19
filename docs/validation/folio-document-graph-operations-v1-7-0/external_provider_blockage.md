---
id: folio_document_graph_operations_v1_7_0_external_provider_blockage
deliverable_id: folio-document-graph-operations-v1-7-0
type: lifecycle-evidence
status: active
observed: 2026-07-18T16:30:00-07:00
---

# External provider blockage evidence — folio-document-graph-operations-v1-7-0

This record documents, honestly, why the intended strict-P3 external-provider
review diversity (Codex/OpenAI alignment seat, Gemini/Google adversarial seat)
could not be dispatched for this deliverable, and why the lifecycle proceeds
under the documented provider-limited fallback contract instead. It is
warning-only evidence. It does not certify strict P3 and does not replace
maintainer review of the draft PR.

## Attempts and denials

1. **Route-profile constraint (workspace policy).** The adopter route profile at
   `.llm-dev/routes.yaml` sets `workspace_access: read-only` and declares
   `cross_family`, `cross_provider`, and `cross_trust` boundaries as `forbid`
   with `failure_policy: halt-and-ask`. Dispatching this deliverable's review
   prompts to the Codex (OpenAI) and Gemini (Google) CLIs would transmit the
   content of a **private** client-adjacent repository to third-party providers,
   which the profile forbids without an explicit per-run cross-provider
   authorization. No such authorization was granted for external transmission.

2. **Boundary preservation instruction.** The controlling orchestration prompt
   (2026-07-18) explicitly states that the authorization to proceed "does not
   authorize technical scope expansion or weakening Folio's canonical-state,
   trust, privacy, review, or cross-client boundaries." Transmitting managed,
   client-scoped frontmatter and repository content to an external provider for
   review would weaken the privacy/trust boundary, so it was not performed.

3. **No indirect retry.** Because the blockage is a standing workspace/route
   policy (not a transient CLI error), no retry or workaround was attempted.
   The `codex` and `gemini` CLIs are present on PATH, but presence does not
   grant authorization to transmit private content to their providers.

4. **`glm` family absent.** The `glm` verifier CLI is not installed on this
   host, so it was unavailable for the D.5 verifier rotation independently of
   the transmission constraint.

## Honesty statement

No prompt, repository file, credential, corpus content, or client data was
transmitted to any external provider during this lifecycle. The review and
verification work that was performed ran in isolated **Claude-family** sessions
(distinct instances with adversarial, alignment, and product lenses), recorded
as provider-limited fallback evidence with truthful `family:` frontmatter and
`strict_p3_certified: false`. Cross-provider external diversity was not achieved.

The draft pull request remains subject to Jonathan Oh's human maintainer review,
which is the release gate. If the workspace/route policy changes to permit
authorized external-provider review, the affected seats can be re-adjudicated
under `re_adjudication_queue` without altering the shipped code.
