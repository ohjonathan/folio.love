---
id: folio-latest-model-policy-v1-6-0-B.1-codex-adversarial
deliverable_id: folio-latest-model-policy-v1-6-0
phase: B.1
role: adversarial
family: codex
evidence_labels_used:
  - direct-run
  - static-inspection
provider_limited_fallback: true
strict_p3_gap: tenant policy blocks cross-provider adversarial dispatch
canonical_p3_evidence: false
fallback_authorization_ref: user authorization on 2026-07-15 to use provider-limited-review-exception for this PR
status: completed
---

# Adversarial Review — folio-latest-model-policy-v1-6-0 / B.1 / codex

> **⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence).**
> Authored under `provider-limited-review-exception` per `user authorization on 2026-07-15 to use provider-limited-review-exception for this PR`.
> Strict-P3 gap: `tenant policy blocks cross-provider adversarial dispatch`.
> This artifact is NOT external-family review evidence and does NOT certify framework strict-P3 closure.

## 1. Input boundary attestation

The review used the Phase A artifact, manifest scope, governing templates, and
current repository bytes. No test result, prior approval, coverage claim, or
guard-discharge statement was accepted as correctness evidence. This is a
docs-only Phase B attack; no Phase C implementation exists to falsify yet.

## 2. Invariant re-derivation

1. A configured enterprise gateway is a routing constraint. Missing or invalid
   state can never construct a public client.
2. After a command report freezes `skip` or `fail`, no new client construction,
   analysis, entity, diagram, depth, or fallback call is reachable.
3. Secrets cross only hidden input -> in-memory validation -> ignored atomic
   mode-0600 env file, never logs/YAML/JSON/repr.
4. Machine output is stable and sanitized for every source/mode combination.
5. Setup cannot publish a secret unless `.folio.env` is effectively ignored,
   including later negation rules.

## 3. Fresh attack-surface derivation

| Attack surface | In scope? | Evidence attempted | Result |
|---|---|---|---|
| process/env-file cohort mixing | yes | presence/blank/opposite-source vectors against §4.2 | specified safely |
| custom gateway SSRF/public fallback | yes | malformed scheme/host/userinfo/query/fragment vectors | specified safely |
| setup ignore-rule negation | yes | `.folio.env` followed by `!.folio.env` | contract gap, X-1 |
| env parser/writer encoding | yes | values containing spaces, `#`, quotes, backslashes, `=` | contract gap, X-S1 |
| symlink and atomic publication | yes | existing/dangling final symlink and replace-failure ordering | mostly specified; recovery gap X-S2 |
| JSON omission/order drift | yes | relevant-only wording vs stable check table | contract gap X-S3 |
| dynamic alias cache | yes | same alias across two runs | forced cross-run miss is safe |
| runtime truncation | yes | truncated primary/retry/fallback exhaustion | preserved v1.5.2 state machine |
| multi-writer attack | no | spec explicitly promises single-operator crash safety only | excluded honestly |

## 4. Assumption attack

| Assumption | Why it might be wrong | Impact if wrong | Reproduction / proof |
|---|---|---|---|
| A matching `.folio.env` line means the file is ignored | A later `!` rule re-includes it | secret can be staged/committed | create `.gitignore` containing `.folio.env\n!.folio.env\n`; `git check-ignore -q .folio.env` exits nonzero |
| Split-once env parsing is obvious | trimming/quoting/comment semantics differ among implementations | setup writes a key that preflight reads differently | write values `a=b`, ` x `, `abc#def`, `"quoted"`, and `c:\\x`; current spec selects no exact byte rule |
| “when relevant” produces stable JSON | some implementations omit inapplicable checks; others emit `skip` | automation cannot compare arrays reliably | compare §4.4 ordering table with its one-record example; presence rule is absent |
| Ordered atomic files explain partial success | a config replace can succeed before env replace fails | operator sees changed non-secret state without precise recovery | inject failure on final `os.replace` after successful earlier replacements |

## 5. Failure mode analysis

| Failure | How it happens | Would we notice? | Reproduction / proof |
|---|---|---|---|
| unignored secret | an existing negation overrides a naïvely detected ignore line | only after `git status`/commit | X-1 command above |
| key corruption | setup quotes/escapes while loader treats remainder literally, or loader strips significant whitespace | provider auth fails; secret may be silently changed | X-S1 sentinel matrix |
| hidden downstream call after skip | a stage recreates a client from env names instead of consuming prepared route | repeated 404 or public-route risk | spec calls for injection; Phase D must patch/count Pass1, diagram, Pass2, chunk, reduce, entity |
| secret in diagnostics | raw SDK exception includes URL/header/body | doctor JSON/log leaks it | sentinel exception tests required by §§4.3, 6.1 |
| stale fallback invoked | unavailable fallback remains in an old tuple list | primary transient failure calls rejected fallback | assert prepared usable list excludes it and old fallback specs are not passed |

## 6. Diagram completeness attack

The command state machine includes fail, skip, run, degraded output, runtime
truncation retry, and exhausted truncation. The architecture diagram is
ambiguous for setup: it routes setup through command preflight even though
setup must perform profile-only validation and must not require deck-local
dependencies. That is the same reproducible structural mismatch identified by
reading §§4.4, 4.7, and diagram 10.1; it should be corrected before B.2.

## 7. Edge case inventory

- absent, empty, whitespace-only, duplicate, invalid-name, and NUL env records;
- process key present-but-empty with a usable env-file key;
- process key with gateway only in env file, and the inverse;
- valid internal HTTP gateway; invalid port; IPv6; userinfo/query/fragment;
- existing/dangling symlink for all setup destinations;
- missing final newline and late negation in `.gitignore`;
- secret values containing `=`, `#`, spaces, quote characters, and backslashes;
- zero-source pattern, one-source, mixed source union, duplicate-only batch;
- six files plus PowerPoint retry, all sharing one report;
- model list with 0, 20, and >20 results, duplicate IDs, lazy second page;
- suggestion source with more than three similar IDs;
- report `skip` followed by mutated `os.environ`;
- dynamic alias cache from a previous command;
- parseable-but-truncated response at single/chunk/reduce stages.

## 8. Security surface

The design correctly rejects shell env execution, process mutation, raw error
serialization, content-bearing probes, key CLI flags, public gateway fallback,
and env-file symlinks. Prepared clients close the time-of-check/time-of-use gap
between env-file resolution and runtime stages. The critical remaining spec
gap is effective gitignore semantics: security depends on Git's final matching
rule, not textual presence of an earlier pattern.

## 9. Issues found

### Blocking (Critical)

| ID | Description | Location | Evidence | Reproduction | Observed vs expected | Suggested action |
|---|---|---|---|---|---|---|
| X-1 | Setup does not define effective gitignore enforcement against later negation rules, although secret publication depends on it. A textual `.folio.env` match can still leave the file unignored. | `phase_a_spec.md` §§4.7, 6.1 | direct-run | In a temp repo write `.gitignore` as `.folio.env\n!.folio.env\n`, create `.folio.env`, then run `git check-ignore -q .folio.env`; exit is nonzero. | A matching line exists but Git exposes the secret; expected effective ignore before secret replace. | Require an effective check equivalent to `git check-ignore`, append a final `/.folio.env` rule when necessary, re-check, and abort before secret write if still exposed. Add negation/idempotence tests. |

### Should-fix (Major)

| ID | Description | Location | Evidence | Reproduction | Observed vs expected | Suggested action |
|---|---|---|---|---|---|---|
| X-S1 | Env writer/parser round-trip grammar is undefined for non-newline key bytes. | §§4.2, 4.7 | static-inspection | Use sentinel values `a=b`, `abc#def`, leading/trailing spaces, quotes, and backslashes; no exact parse result can be derived. | Multiple implementations comply but disagree. | Define exact literal-remainder grammar and round-trip tests; or reject unsupported bytes explicitly. |
| X-S2 | Partial setup publication lacks a mandatory safe recovery result. | §§3.3, 4.7 | static-inspection | Fail the final env replace after gitignore/config succeeds. | Secret stays safe, but operator cannot tell which non-secret files changed. | Return a sanitized changed-destination list plus rerun guidance; never include values. |
| X-S3 | Stable doctor JSON does not say whether every check ID is always emitted as `skip` or irrelevant checks are omitted. | §4.4 | static-inspection | Compare no-source, transcript, DOCX, and PPTX reports against the example. | Multiple array shapes satisfy “when relevant.” | Emit all stable IDs in fixed order or define exact per-command presence matrices; test full equality. |
| X-S4 | The phrase “all provider construction is forbidden for skip/fail” includes the bounded model probe that creates the report. | §4.4 | static-inspection | Follow unavailable-model transition: client+retrieve precede `skip`. | Literal contract contradicts its own probe. | Scope zero-call rule to all calls after report freeze; count preflight separately. |

#### Reachability gaps

Until X-S1/X-S3 are resolved, no exact end-to-end input can prove env
round-tripping or JSON array stability. All other new rules have concrete test
vectors in §§6.1–6.2.

### Minor

None.

## Verdict

Request changes

X-1 is a secret-publication blocker with a concrete Git reproduction. Resolve
it, the setup-vs-command-preflight diagram edge, and X-S1 through X-S4 before a
full B.2 review. This verdict is warning-only provider-limited evidence.

## Notes

Same-provider adversarial review is permitted only under the named user
exception and remains non-canonical. No implementation tests or provider calls
were run, and no strict-P3 closure is claimed.
