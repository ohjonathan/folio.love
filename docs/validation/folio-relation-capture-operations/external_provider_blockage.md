# External provider blockage — folio-relation-capture-operations

**Deliverable:** folio-relation-capture-operations
**Date first observed:** 2026-07-19
**Blockage category:** provider_policy (route-profile enforced)

## Summary

Cross-provider review diversity (Codex/OpenAI and Gemini/Google seats) required
for strict P3 could not be executed for this deliverable. The adopter route
profile at `.llm-dev/routes.yaml` sets, for every non-Claude route:

```
execution_risk:
  workspace_access: read-only
failure_policy:
  cross_family_boundary: forbid
  cross_provider_boundary: forbid
  cross_trust_boundary: forbid
```

Transmitting this private repository's source, spec, and diff content to an
external provider CLI (codex / gemini) would cross the `cross_provider_boundary`
and `cross_trust_boundary` that the operator-owned route profile forbids. The
route profile's `failure_policy.mode: halt-and-ask` therefore halts rather than
transmitting. No authorization to relax this boundary for this deliverable was
given; on the contrary, the controlling orchestration prompt (2026-07-19)
explicitly forbids corpus/content publication and directs use of the documented
provider-limited fallback when a provider or harness is unavailable.

`scripts/llm-dev doctor` reports the `codex` and `gemini` worker CLIs as present
on PATH. Their **presence on PATH does not authorize cross-provider content
transmission**; the binding constraint is the route profile's forbidden
provider/trust boundaries, not CLI availability.

## Affected phases and roles

| Family | Provider | Phases | Role(s) |
|--------|----------|--------|---------|
| codex  | openai   | B.1, B.2, D.2, D.5 | alignment, verifier |
| gemini | google   | B.1, B.2, D.2, D.5 | adversarial, verifier |

## Fallback taken

Independent, isolated Claude-family sessions performed the peer / alignment /
adversarial / product review lenses and the verifier lenses, adversarially
prompted and run in sessions distinct from the Phase-C authoring session. This
is genuine independent review but **not** cross-provider strict-P3 diversity.

`scripts/llm-dev verify-lifecycle --mode provider-limited-fallback` reports the
run as INCOMPLETE, which is the truthful state. Strict P3 is **not** certified.
Maintainer PR review by Jonathan Oh is the release gate.

## Retry policy

No retry. The forbiddance is a standing operator route-profile policy, not a
transient outage; retrying would not change the boundary decision.
