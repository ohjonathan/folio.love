---
id: folio-latest-model-policy-v1-6-0-consolidated-falsification-followup
deliverable_id: folio-latest-model-policy-v1-6-0
phase: post-D.6
role: external-falsification-followup
family: claude
status: complete_for_draft_pr_review
provider_limited_fallback: false
canonical_p3_evidence: false
---

# Consolidated falsification follow-up for PR #88

**Comment:** `issuecomment-4998300561`
**Reviewed head:** `1735d71`
**Corrected code head:** `feb87048302f45aafcf91a71f1220f0b2f659fc0`
**Run date:** 2026-07-16

## Outcome

Every item in the consolidated review was reproduced or traced to its exact
contract. The high-severity model-policy outcome, both medium secret-corruption
paths, both cheap contract gaps, the low host-isolation gap, and the validation
evidence correction are all accepted and implemented. No explicit configured
model is rewritten, and graceful non-LLM operation remains the default.

## Finding-by-finding closure

| Finding | Decision | Correction |
|---|---|---|
| Retired Sonnet 4 points at the previous generation | Accepted for Folio's effective policy target | Policy `2026-07-16.2` makes `claude-sonnet-5` the Anthropic default and effective migration target. Documentation preserves the source distinction: Anthropic's retirement table directly points to 4.6, while Folio deliberately chains that hop to the current 4.6-to-5 migration recommendation. |
| Current flagship is classified unknown | Accepted | Exact known-stable Anthropic IDs now include Sonnet 5 and the dated current set. The broad `endswith("-4-6")` inference is removed, so private look-alikes remain unknown. |
| Sonnet 5 request shape would reject Folio's temperature | Accepted as required runtime closure | Exact dated post-Opus-4.6 IDs omit `temperature`; legacy 4.6 and private gateway IDs retain it. The Anthropic SDK floor is `>=0.114.0`, the first release with explicit Sonnet 5 support. |
| Thinking-first Sonnet 5 response breaks `content[0].text` | Accepted as required runtime closure | The adapter joins only visible `text` blocks, regardless of position, and never exposes thinking, redacted-thinking, or refusal blocks. Thinking-first and multi-text regressions cover the response shape. |
| Unicode record terminator truncates a newly written secret | Accepted | Reader and writers share the full `str.splitlines` terminator contract. Secret, gateway, and direct-upsert validation reject NUL plus CR, LF, VT, FF, FS, GS, RS, NEL, LS, and PS. |
| Updating a corrupted env record grafts its stale tail | Accepted | `_split_line_ending` recognizes the same complete boundary set. Setup repairs the former writer's extended-terminator duplicate-tail shape while preserving unrelated records; ordinary duplicates remain fatal. |
| Doctor JSON omits degraded state and CLI uses `checks[7:]` | Accepted | Schema `1.0` now includes a computed `degraded` boolean. Named local/LLM check-ID groups replace positional slicing in serialization and CLI decisions. |
| No representative v1.5 config load test | Accepted | A v1.5-shaped profiles/routing/providers/conversion fixture loads unchanged, including its explicit historical model IDs and gateway fields. |
| PDF batch test depends on host Poppler | Accepted | The unit test now mocks command preflight like its siblings, leaving dependency readiness to dedicated preflight tests. |
| D.6 said there were no code blockers | Falsified and corrected | The original text remains as historical evidence. This follow-up, the D.4/D.6 addenda, tracker, retrospective, and new validation quartet record that external falsification found real blockers after the provider-limited gate. |

## Source adjudication

The consolidated comment overstates one vendor-source detail: Anthropic's
deprecation table still maps exact retired `claude-sonnet-4-20250514` directly
to `claude-sonnet-4-6`. Anthropic separately documents Sonnet 5 as the current
drop-in upgrade from 4.6. Folio therefore does not claim a direct vendor map to
5; it records a product-level effective migration target that deliberately
chains the two documented hops.

Primary sources: Anthropic's
[model deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations),
[model IDs and versions](https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions),
[Sonnet 5 migration guidance](https://platform.claude.com/docs/en/about-claude/models/whats-new-sonnet-5),
[Messages API](https://platform.claude.com/docs/en/api/messages/create), and
[Python SDK v0.114.0 release](https://github.com/anthropics/anthropic-sdk-python/releases/tag/v0.114.0).

## Security and compatibility invariants

- Explicit configured model IDs remain byte-for-byte unchanged.
- Unknown/private Anthropic IDs do not inherit public-model request changes.
- Anthropic response extraction returns only visible text and does not expose
  thinking blocks.
- Process and env-file credential cohorts remain complete and non-mixing.
- Setup still refuses normal duplicate selected assignments and never logs a
  secret or gateway value.
- Doctor output remains sanitized; `degraded` is derived only from stable check
  IDs and reason state.
- The PR remains draft; this follow-up does not authorize merge or release.

## Validation status

Focused implementation validation passed with `423 passed, 2 skipped`. The
complete suite passed with `2438 passed, 5 skipped` on Python 3.10, Python 3.13,
and the local interpreter. Clean-wheel PPTX/Anthropic checks, manifest 4/4,
scope 2/2, and aggregate 22/22 passed. GitHub Actions runs
[`29559576734`](https://github.com/ohjonathan/folio.love/actions/runs/29559576734)
and
[`29559579300`](https://github.com/ohjonathan/folio.love/actions/runs/29559579300)
both passed on the corrected code head for Python 3.10 and 3.13.
