---
id: converter-diagram-retry-library-lock-hardening_external_provider_blockage
deliverable_id: converter-diagram-retry-library-lock-hardening
phase: B.1
role: blockage-evidence
family: claude-opus
status: completed
---

# External-provider blockage — converter diagram-retry library-lock hardening

**Blockage category:** `provider_policy` (route-profile enforced).

**Affected seats:** the external-provider review/verifier lenses for phases
B.1, D.2, and D.5 — Codex (OpenAI) alignment and Gemini (Google) adversarial /
verifier.

**Cause.** The adopter route profile `.llm-dev/routes.yaml`
(`profile_id: folio-love-default`) sets `execution_risk.workspace_access:
read-only` and, for every route, `failure_policy.cross_provider_boundary:
forbid` / `cross_trust_boundary: forbid`. Dispatching these seats would require
transmitting this private repository's source to an external provider CLI, which
crosses a forbidden boundary and halts. `glm` is absent from the host.

**What was done instead (documented provider-limited fallback).** The peer,
alignment, adversarial, and verifier lenses ran as independent, isolated
Claude-family sessions — genuine independent review (separate sessions,
adversarial prompts) but **not** cross-provider strict-P3 diversity. The
deliverable author family is `claude-opus`; the review lenses used the
Claude family as well.

**Honest status.**

- Strict P3 is **NOT** certified for this deliverable.
- `verify-lifecycle --mode provider-limited-fallback` is expected to report the
  lifecycle as explicitly incomplete (no cross-provider receipts). That
  non-zero result is the truthful state, not a failure to be worked around.
- The draft PR remains subject to the human maintainer's review, which is the
  gate.

**Retry policy.** No retry. The route-profile forbiddance is a deliberate
operator policy, not a transient outage. If cross-provider review later becomes
runnable, re-adjudicate B.1 / D.2 / D.5 for strict P3.

**No secrets or identities** are recorded here or in any lifecycle artifact:
no credentials, no usernames, no machine paths, no corpus identifiers.
