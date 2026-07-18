---
id: folio-latest-model-policy-v1-6-0-D.2-codex-ux-product
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.2
role: product
family: codex-ux
evidence_labels_used:
  - static-inspection
  - credential-free-tests
status: completed
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks configured external reviewer families
canonical_p3_evidence: false
fallback_authorization_ref: user authorization on 2026-07-15
---

# Product review — v1.6.0 implementation

> **Provider-limited fallback artifact: warning-only.** This same-provider
> review was authorized by the user on 2026-07-15. It is not external-family
> evidence and does not certify strict-P3 closure.

## Product outcome

Approve for a draft PR after D.4 corrections. The implementation turns issue #82's fragmented setup,
dependency, provider, and gateway failures into one understandable readiness
flow while preserving Folio's default promise: deterministic source capture can
continue when optional LLM analysis cannot.

## Workflow review

| User journey | Result | Product assessment |
|---|---|---|
| Check an installation | `folio doctor` labels each fixed check `PASS`, `WARN`, `FAIL`, or `SKIP` and names affected workflows when no source is supplied. | Clear and actionable; JSON and human output express the same decision. |
| Check a specific source or directory | Source selection, extraction, Poppler, renderer, and applicable LLM checks run without creating output. | Prevents late surprises and supports scripts through the stable envelope. |
| Configure an LLM | `folio setup llm` prompts invisibly, preserves unrelated config, validates the exact model, and publishes an ignored mode-0600 env file. | Safe default path with no secret command-line option or shell-history leak. |
| Convert without usable LLM | Default mode emits one degradation warning, suppresses provider calls, and saves explicitly flagged output. | Preserves the graceful-conversion product promise without pretending analysis ran. |
| Require analysis | `--require-llm` exits before output when the applicable route is unusable. | Predictable automation contract; no partial artifact ambiguity. |
| Use an enterprise gateway | Missing or invalid explicit gateway configuration disables the route rather than reaching a public endpoint. | Correct fail-closed behavior for enterprise credentials. |
| Encounter an unavailable model | The exact ID remains configured; up to three provider-returned suggestions are advisory. | Avoids surprising or unauthorized model substitution. |
| Install PPTX support | Plain package installation includes the MarkItDown PPTX extra. | Removes the issue's primary setup trap. |

## Copy and accessibility checks

- Human output uses words in addition to color-independent status semantics.
- Strict failure says that no output was created; degraded output records a
  machine-readable reason and visible review flag.
- Setup success output contains profile/model/path information but never a key
  value, fingerprint, or credential-bearing URL.
- Invalid configuration is rendered through sanitized checks in doctor JSON,
  rather than a traceback or raw secret-bearing input.
- The README covers the normal path, strict mode, gateways, env-file cohorts,
  legacy PPT limits, model suggestions, and direct-Python compatibility.

## Findings

### Blocking

None.

### Should-fix

None.

### Minor

None after D.4. Peer, alignment, and adversarial review initially found the
bounded-list certainty error, dynamic-fallback cache policy, missing ingest
policy metadata, process-only gateway migration failure, eager irrelevant
inspectors, and two Google SDK-shape defects. Each was corrected and received
post-fix approval before canonical consolidation.

## Evidence

The complete credential-free suite passes on Python 3.10, 3.13, and the local
3.14 environment with `2358 passed, 5 skipped` in each environment. The clean
plain-wheel PPTX smoke passes. No live gateway or provider credential was used.

## Verdict

Approve for maintainer review in a draft PR. Do not merge, tag, publish, or
close issue #82 from this warning-only product review. Strict P3 remains false.
