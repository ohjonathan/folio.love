---
id: folio-latest-model-policy-v1-6-0-B.2-codex-adversarial
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.2
role: adversarial
family: codex
evidence_labels_used:
  - direct-run
  - static-inspection
status: completed
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks cross-provider adversarial dispatch
canonical_p3_evidence: false
fallback_authorization_ref: frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:460-488
---

# Adversarial Review — folio-latest-model-policy-v1-6-0 / B.2 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `frameworks/manifests/folio-latest-model-policy-v1-6-0.yaml:460-488`.
> Strict-P3 gap: `tenant policy blocks cross-provider adversarial dispatch`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Input boundary attestation

The review used spec v1.3, the original v1.1 B.2 findings, the B.1 adversarial
inventory, the manifest, the governing adversarial template, and current
repository bytes. Earlier reviews were used only as attack inventories; no
prior approval, suite outcome, coverage claim, or guard-discharge statement
was accepted as proof.

## 2. Invariant re-derivation

1. Setup may replace `.folio.env` only when Git cannot already track or expose
   the resulting secret.
2. Env-file values must survive setup-write/config-read byte-for-byte without
   acquiring shell semantics.
3. Each setup replace is atomic, and partial publication must remain secret-safe
   and diagnosable without printing values.
4. Doctor JSON has one fixed envelope and one fixed twelve-check array shape.
5. `skip` and `fail` forbid downstream calls after report freeze; bounded model
   lookup used to compute that report is not retroactively a zero-call run.

## 3. Assumption attack

### Fresh attack-surface derivation

| Attack surface | In scope? | Evidence attempted | Result |
|---|---|---|---|
| later gitignore negation | yes | `.folio.env`, then `!.folio.env`, then final `/.folio.env` | B.1 X-1 prose defect is closed; Git reports ignored |
| already-tracked `.folio.env` | yes | force-add file, then inspect v1.3 ordering/index contract | X-2-1 closed before prompt or publication |
| inert env grammar | yes | spaces, `#`, quotes, backslashes, additional `=`, CR/newline/NUL | B.1 X-S1 closed; writer-to-loader byte sentinel is now mandatory |
| setup partial publication | yes | fail final replace after earlier non-secret replaces | B.1 X-S2 closed for the declared single-operator envelope |
| JSON shape | yes | compare normative twelve-check rule with labeled record excerpt | X-2-3 closed |
| zero-call circuit breaker | yes | trace lookup -> frozen skip -> degraded pipeline | X-2-2 closed consistently in scope, service, and diagram |
| omitted setup profile | yes | invalid route, routed profile, existing `default`, no profile | deterministic precedence and error behavior specified |
| setup/source-preflight separation | yes | trace architecture edge and §4.7 | B.1 diagram mismatch closed |
| multi-writer race | no | checked declared concurrency boundary | explicitly excluded as single-operator only |

| Assumption | Why it might be wrong | Impact if wrong | Reproduction / proof |
|---|---|---|---|
| The index check might occur after secret capture or a write | A late check would still expose the secret in memory or on disk | tracked secret enters a Git diff | v1.3 requires the check before hidden prompt **or any publication** at `phase_a_spec.md:410-416` |
| The single JSON record might still define a one-item array | A record excerpt can be mistaken for the complete envelope | version-1.0 consumers see variable shape | `phase_a_spec.md:231-253,271-287` requires twelve records and labels the object an excerpt |
| “zero provider calls” might still include model lookup | Lookup happens before the command decision freezes | false circuit-breaker accounting | `phase_a_spec.md:65-68,263-266,650-653` consistently separates lookup from downstream calls |

## 4. Failure mode analysis

| Failure | How it happens | Would we notice? | Reproduction / proof |
|---|---|---|---|
| tracked secret replacement | `.folio.env` is already indexed | yes; v1.3 aborts before prompt/publication and requires tracked/intent-to-add tests | `phase_a_spec.md:410-416,474-481` |
| unstable JSON consumer | implementation treats the record excerpt as the entire array | yes; full-array contract and stable-envelope test detect it | `phase_a_spec.md:231-287,486-488` |
| incorrect zero-call assertion | tests combine preflight lookup with downstream calls | yes; v1.3 records lookup separately and freezes the zero-call boundary | `phase_a_spec.md:65-68,263-266` |
| final env replace failure | gitignore/config succeed and env replace fails | yes; changed paths and rerun guidance are required, with old env intact | `phase_a_spec.md:418-425` |

## 5. Diagram completeness attack

The architecture correctly separates setup's profile-only validation from
source/dependency command preflight. The command state diagram now labels
`SKIP` as zero **downstream** calls after report freeze, matching §4.4. The
setup publisher diagram does not draw its partial-failure path, but §§4.5 and
4.7 specify that path sufficiently; no diagram blocker remains.

## 6. Edge case inventory

- `.gitignore` with a late negation, repeated setup, and no final newline;
- untracked, ignored, tracked, assume-unchanged, and intent-to-add `.folio.env`;
- values containing empty string, spaces, `#`, quotes, backslashes, and `=`;
- CR, LF, NUL, malformed names, duplicate selected names, and full-line comments;
- failure at each of the three ordered replaces and process death between them;
- all twelve checks across no-source, transcript, DOCX, deck, mixed, skip, fail;
- model unavailable after one retrieve/list and zero downstream calls thereafter.
- omitted `--profile` with valid routed primary, existing `default`, no profile,
  and a structurally invalid route reference.

## 7. Security surface

The literal-remainder grammar and mandatory writer-to-loader sentinel close
shell parsing and round-trip ambiguity. The final anchored rule plus Git-engine
verification closes B.1 X-1 for untracked files. V1.3 separately checks tracked
and intent-to-add entries before secret input or publication, never auto-untracks,
and requires safe tests. Partial-publication diagnostics disclose paths only.
No unresolved security blocker was found in the amended scope.

## 8. Issues found

### Blocking (Critical)

None.

### Should-fix (Major)

None.

### Minor

None.

## 9. Amendment verification

| Original finding | V1.3 amendment | Evidence | Status |
|---|---|---|---|
| X-2-1 — tracked secret exposure | Refuse indexed and intent-to-add `.folio.env` before hidden input or any write; never auto-untrack; test both cases | `phase_a_spec.md:410-416,474-481`; direct-run exploit from the original review remains the negative control | Resolved |
| X-2-2 — contradictory zero-call wording | Scope, service contract, and diagram all use the post-freeze downstream boundary; bounded lookup is recorded separately | `phase_a_spec.md:65-68,263-266,650-653` | Resolved |
| X-2-3 — one-record JSON ambiguity | Envelope has four named keys, `checks` has all twelve records, and the displayed object is explicitly a representative excerpt | `phase_a_spec.md:231-253,271-287,486-488` | Resolved |
| B.1 X-S1 — env grammar testability | Setup writes grammar sentinel values and the config/cohort resolver must reproduce their exact bytes | `phase_a_spec.md:171-182,474-481` | Resolved |
| Setup profile omission | Explicit deterministic precedence selects routed primary, existing `default`, or new `default`; invalid routes remain errors | `phase_a_spec.md:370-389,474-481` | Verified |

## Verdict

Approve

Spec v1.3 closes X-2-1, X-2-2, and X-2-3 with implementable contracts and
explicit verification reachability. No blocking, major, or minor design issue
remains in this re-review.

## Notes

The original direct-run Git negative control remains recorded: final anchor
after negation `check-ignore=0`; tracked file `check-ignore=1`,
`check-ignore --no-index=0`, and `git ls-files --error-unmatch=0`. V1.3 now
requires an independent index refusal before prompt/publication. No secret,
provider call, or implementation test was used. This same-provider artifact is
warning-only and does not certify strict P3.
