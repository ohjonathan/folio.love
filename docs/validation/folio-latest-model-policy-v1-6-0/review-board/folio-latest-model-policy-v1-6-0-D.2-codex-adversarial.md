---
id: folio-latest-model-policy-v1-6-0-D.2-codex-adversarial
deliverable_id: folio-latest-model-policy-v1-6-0
phase: D.2
role: adversarial
family: codex
evidence_labels_used:
  - direct-run
  - static-inspection
status: completed
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks cross-provider adversarial dispatch
canonical_p3_evidence: false
fallback_authorization_ref: frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:462-488
---

# Adversarial Review — folio-latest-model-policy-v1-6-0 / D.2 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:462-488`.
> Strict-P3 gap: `tenant policy blocks cross-provider adversarial dispatch`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Input boundary attestation

The review used the current diff/artifact bytes, the approved Phase A v1.3
specification, manifest scope, and operational commands. Because this worker
had previously implemented the setup subtask in the same session, retained
context included that worker's own setup-suite counts. Those counts were
excluded from review evidence. The implementation suite and every finding
reproduction cited below were run fresh after the adversarial assignment.

No prior verdict, approval, claimed guard discharge, or coverage-sufficiency
statement was accepted as evidence. The review derived its attack surfaces
before consulting any other review-board finding.

After X-1 and X-2 were corrected, the same production-shaped probes were run
again against the current working tree. The closure decision below uses those
fresh post-fix results, a fresh six-test regression slice, and a fresh run of
the complete provider/setup/preflight module set.

## 2. Invariant re-derivation

1. Every provider must normalize a provider-native output-limit signal to
   `ProviderOutput.truncated=True`; a truncated response is discarded even when
   its JSON looks complete enough to parse.
2. Every selected profile's model preflight is content-free and bounded to at
   most one retrieve/get call plus one list call, one page, twenty records,
   three suggestions, and a five-second request timeout.
3. A frozen `skip` or `fail` report is a circuit breaker: no downstream client,
   analysis, entity, diagram, depth, or fallback call may occur.
4. A frozen `run` report supplies the exact prepared primary and usable
   fallback clients; runtime stages do not re-resolve credentials or gateways.
5. Process and env-file credentials form indivisible per-profile cohorts, and
   a configured gateway can never fall back to a provider's public endpoint.
6. Setup publishes no secret until Git ignore/index safety is established and
   writes the env file atomically with mode `0600`.

### Fresh attack-surface derivation

| Attack surface | In scope? | Evidence attempted | Result |
| --- | --- | --- | --- |
| Provider-native truncation normalization | yes | Exercised real `google-genai` `FinishReason.MAX_TOKENS` against the adapter before and after correction | **Passed post-fix: X-1 closed** |
| Lazy/paginated model listings | yes | Exercised a real `google.genai.pagers.Pager` with a short first page and next token before and after correction | **Passed post-fix: X-2 closed** |
| Retrieve/list/record/suggestion bounds for ordinary list shapes | yes | Focused provider/preflight suite plus static call-path inspection | No additional reproduced defect |
| Credential-cohort mixing and explicit gateway failure | yes | Blank/present process key, opposite-source gateway, invalid URL, and pre-SDK failure tests | No reproduced defect |
| Frozen skip/fail downstream circuit breaker | yes | Converter, batch, and ingest integration paths; exact prepared-route inspection | No reproduced defect |
| Setup secret publication | yes | Symlink, tracked destination, gitignore negation, replace failure, mode, and hidden-input tests | No reproduced defect |
| Base-wheel PPTX extraction | yes | Fresh wheel, isolated environment, generated real PPTX, import outside repository | Passed |
| Live credential authentication | no | No credentials are required to falsify the adapter contracts | Excluded; no live content/provider call made |
| Multi-writer setup concurrency | no | Phase A explicitly promises single-operator crash safety only | Excluded by approved scope |
| Quote-grounding performance | no | The approved assumptions defer the optional performance concern | Excluded from this correctness review |

## 3. Assumption attack

| Assumption attacked | Why it was unsafe | Post-fix disposition | Closure proof |
|------------|------------------------|----------------------|---------------|
| Provider finish reasons stringify to their bare values | Python string-valued enums normally stringify as `Class.MEMBER`, and Google's SDK uses such an enum | Corrected: the adapter normalizes enum `.name`, `.value`, and dotted string forms | X-1 now prints `SDK_ENUM_STR FinishReason.MAX_TOKENS` and `FOLIO_TRUNCATED True` |
| Taking twenty items from a provider list object means reading one page | Google's `Pager.__next__` automatically invokes `next_page()` when the current page is exhausted | Corrected: Google page-shaped responses read the current `page` collection directly and unknown Google iterables are not consumed | X-2 now reports one first-page record and `PAGER_EXTRA_NETWORK_CALLS 0` |
| A green string-fixture truncation test represents the production SDK | A literal `"MAX_TOKENS"` does not reproduce the production enum's string form | Corrected: an enum-shaped regression now protects the production representation | `test_analyze_detects_real_enum_shaped_truncation` passed in the six-test closure slice |
| Bounded-prefix absence always proves a configured model unavailable | A non-404 retrieve failure plus absence from the first twenty list records does not prove global absence | Corrected: only an explicit status-code 404 authorizes `unavailable`; other retrieve/list ambiguity is `inconclusive` | The focused 404 and non-definitive lookup regressions both passed |

## 4. Failure mode analysis

| Failure challenged | Preventive implementation | Post-fix observation |
|---------|---------------------------|----------------------|
| Truncated Gemini JSON is treated as complete | Finish reason normalization accepts enum name/value and dotted string shapes before comparing with `MAX_TOKENS` | Real SDK enum returned `truncated=True`; the truncation orchestrator can now discard and escalate it |
| Model preflight crosses the one-page boundary | Google pager handling reads `response.page` without invoking the pager iterator | Real `Pager` made zero next-page callbacks; `record_count` was the one current-page record |
| Preflight latency becomes multiplicative | Unknown Google iterable shapes are treated as inconclusive instead of iterated | No hidden paging route remained in the reviewed helper |
| Bounded list absence is mislabeled unavailable after a transient retrieve error | Exact lookup failure becomes definitive only for a structured HTTP 404; otherwise the outcome stays `inconclusive` | Both the explicit-404 and non-definitive bounded-prefix regressions passed |
| Setup writes a replacement key but leaves a process-only gateway outside its env-file cohort | When an existing process API key selects the process cohort, setup captures its paired process gateway and publishes both replacement values to `.folio.env` | The migration regression passed and verified both names in the resulting env file |

## 5. Diagram completeness attack

The Phase A state diagram's runtime-truncated branch is now reachable for the
production Google enum shape: X-1 returned `truncated=True` under the real SDK.

The architecture's one-first-page Google lookup edge is also restored. X-2
read only the pager's current page and did not invoke the next-page callback.
No other missing component or inverted edge was reproduced in re-review.

## 6. Edge case inventory

- plain-string, string-valued enum, unknown enum, missing candidate, and empty
  candidate truncation signals;
- parseable-but-truncated and malformed-truncated output at single, chunk, and
  reduce stages;
- first list page with 0, 1, 19, or 20 records, with and without a next token;
- lazy page iterator whose first page is short and whose later page raises;
- twenty safe model IDs plus an unsafe/injection-shaped provider record;
- duplicate and cross-provider suggestions, capped at three;
- process API key present-but-blank while the env file contains a complete
  credential/gateway pair;
- process API key with gateway only in the env file and the inverse;
- missing, invalid, userinfo-bearing, query-bearing, control-character, and
  internal-HTTP gateway values;
- empty, duplicate-only, six-file, mixed-format, and retrying batches;
- `skip`/`fail` report followed by process-environment mutation;
- existing and dangling symlinks for all setup destinations;
- tracked or intent-to-add `.folio.env`, late gitignore negation, and failure
  during each publication step;
- wheel execution outside the repository with `PYTHONPATH` removed.

## 7. Security surface

The reviewed code keeps API keys and resolved gateway values out of report
serialization and object representations, rejects credential cohort mixing,
and fails explicit gateway validation before SDK construction. Setup offers no
plaintext key option and its focused filesystem tests cover the primary secret
publication hazards.

The X-1 integrity path and X-2 excess-network path are closed: provider-declared
Google truncation is preserved, and a Google pager cannot silently extend the
reviewed lookup beyond its current page. Neither closure reproduction used a
credential, transmitted content, or contacted a model endpoint.

## 8. Issues found

### Blocking (Critical) — closed

| ID | Original defect | Correction reviewed | Closure evidence | Status |
|----|-----------------|---------------------|------------------|--------|
| X-1 | Google `FinishReason.MAX_TOKENS` was returned as `truncated=False`, bypassing discard/retry/fallback. | Normalize enum `.name`, `.value`, and dotted rendered forms before comparison; add an enum-shaped regression. | The unchanged real-SDK reproduction now prints `FOLIO_TRUNCATED True`; the focused enum regression passes. | **Closed** |
| X-2 | Iterating Google's auto-paging `Pager` crossed the first-page boundary while under-reporting network activity. | Read the current Google `page` collection directly and decline to iterate unknown Google iterable shapes; add a pager-shaped regression. | The real `Pager` reproduction now prints `REPORTED_RECORD_COUNT 1` and `PAGER_EXTRA_NETWORK_CALLS 0`; the focused pager regression passes. | **Closed** |

#### X-1 exact reproduction

```bash
./.venv/bin/python -m pip install --disable-pip-version-check \
  --target /private/tmp/folio-google-genai-probe 'google-genai>=1.0'
PYTHONPATH=/private/tmp/folio-google-genai-probe:. ./.venv/bin/python - <<'PY'
from types import SimpleNamespace
from unittest.mock import MagicMock
from google.genai import types
from folio.llm.providers import GoogleAnalysisProvider
from folio.llm.types import ProviderInput

print("SDK_ENUM_STR", str(types.FinishReason.MAX_TOKENS))
client = MagicMock()
client.models.generate_content.return_value = SimpleNamespace(
    text='{"summary":"complete-looking"}',
    candidates=[SimpleNamespace(finish_reason=types.FinishReason.MAX_TOKENS)],
    usage_metadata=None,
)
out = GoogleAnalysisProvider().analyze(
    client,
    "gemini-test",
    ProviderInput(prompt="probe", max_tokens=8),
)
print("FOLIO_TRUNCATED", out.truncated)
PY
```

Post-fix closure output:

```text
SDK_ENUM_STR FinishReason.MAX_TOKENS
FOLIO_TRUNCATED True
```

#### X-2 exact reproduction

```bash
PYTHONPATH=/private/tmp/folio-google-genai-probe:. ./.venv/bin/python - <<'PY'
from types import SimpleNamespace
from unittest.mock import MagicMock
from google.genai.pagers import Pager
from folio.llm.providers import GoogleAnalysisProvider

next_response = SimpleNamespace(
    models=[SimpleNamespace(name=f"models/page-two-{i}") for i in range(19)],
    next_page_token="",
    sdk_http_response=None,
)
page_request = MagicMock(return_value=next_response)
first_response = SimpleNamespace(
    models=[SimpleNamespace(name="models/page-one-0")],
    next_page_token="page-2",
    sdk_http_response=None,
)
pager = Pager("models", page_request, first_response, {"page_size": 20})
client = MagicMock()
client.models.get.side_effect = RuntimeError("missing")
client.models.list.return_value = pager
result = GoogleAnalysisProvider().preflight(client, "gemini-missing")
print("OUTCOME", result.outcome)
print("REPORTED_CALL_COUNT", result.call_count)
print("REPORTED_RECORD_COUNT", result.record_count)
print("LIST_METHOD_CALLS", client.models.list.call_count)
print("PAGER_EXTRA_NETWORK_CALLS", page_request.call_count)
PY
```

Post-fix closure output:

```text
OUTCOME inconclusive
REPORTED_CALL_COUNT 2
REPORTED_RECORD_COUNT 1
LIST_METHOD_CALLS 1
PAGER_EXTRA_NETWORK_CALLS 0
```

### Should-fix (Major)

| ID | Description | Location | Evidence | Reproduction | Observed vs expected | Suggested action |
|----|-------------|----------|----------|--------------|----------------------|------------------|
| — | No additional major finding is needed beyond the two directly reproduced release blockers. | — | — | — | — | — |

#### Reachability gaps

| New rule family | End-to-end adversarial trigger | Result |
|---|---|---|
| Provider-native truncation normalization | Real Google finish-reason enum | Reached and passed post-fix; X-1 closed |
| One-page model listing | Real Google pager with a next token | Reached and passed post-fix; X-2 closed |
| Fail-closed gateway/cohort selection | Missing/invalid/opposite-cohort gateway matrices | Reached in the focused config/provider/preflight suite |
| Frozen skip/fail circuit breaker | Conversion and ingest reports with provider-call sentinels | Reached in focused integration tests |
| Setup index/ignore/symlink/atomic rules | Tracked, intent-to-add, negated-ignore, symlink, and injected replace errors | Reached in focused setup tests |

No new validation-layer rule lacked a constructible trigger. The two rules
whose production shapes were absent from the original tests now have both
production-shaped direct probes and focused regression coverage.

### Minor

| ID | Description | Location | Evidence | Reproduction | Observed vs expected | Suggested action |
|----|-------------|----------|----------|--------------|----------------------|------------------|
| — | No separate minor finding. | — | — | — | — | — |

## Verdict

Approve

X-1 and X-2 are closed under the same credential-free, production Google SDK
shapes that originally reproduced them. The adjacent model-lookup correction
now distinguishes explicit 404 absence from inconclusive bounded-prefix
lookup, and setup migrates a process-selected gateway with the replacement key
into one env-file cohort. The focused closure slice and full related modules
are green. This approval applies to the reviewed implementation lane only;
this warning-only same-provider artifact does not certify strict-P3 closure.

## Notes

Reviewed branch `codex/folio-latest-model-policy-v1-6-0` at HEAD
`e5232968123ee60ffaaeae891c350b0dc09b13ed` with the uncommitted v1.6.0 tree.

Fresh direct-run evidence:

- Pre-fix focused release suite: `427 passed, 2 skipped in 17.14s`.
- Plain-wheel real-PPTX smoke: `plain-install-pptx: PASS` in a fresh virtual
  environment outside the repository.
- Post-fix Google SDK enum reproduction: `FOLIO_TRUNCATED True` for
  `FinishReason.MAX_TOKENS`.
- Post-fix real Google pager reproduction: first-page `record_count == 1`,
  `call_count == 2`, and zero next-page callbacks.
- Post-fix targeted closure slice: `6 passed in 0.05s`, covering the enum,
  pager, explicit-404 lookup, inconclusive lookup, Anthropic lookup sanitation,
  and setup process-cohort migration.
- Post-fix provider/setup/preflight modules: `183 passed, 2 skipped in 13.66s`.
- `git diff --check`: exit `0`, no output.
- Both mandatory Phase-D test-blessed-divergence greps: exit `1`, no matches.

No implementation file was changed by this reviewer. No live credential was
created or used. Same-provider review is authorized only by the named fallback
exception; strict P3 remains unsatisfied.
