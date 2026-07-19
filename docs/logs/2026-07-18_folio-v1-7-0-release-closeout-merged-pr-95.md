---
id: log_20260718_folio-v1-7-0-release-closeout-merged-pr-95
type: log
status: active
event_type: release
source: claude-code
branch: main
created: '2026-07-18'
---

# folio v1.7.0 release closeout merged (PR #95)

## Summary

Merged the Folio v1.7.0 release-bookkeeping closeout (PR #95, merge commit
`9aa805e`) into `main`: corrected the README graph-command synopses/prose to
match the shipped CLI, dated the v1.7.0 CHANGELOG entry so the tag target does
not describe itself as unreleased, and recorded evidence-backed release status.

## Goal

Make the v1.7.0 release documentation accurate and tag-ready without changing
runtime behavior, and resolve release bookkeeping (v1.6.0 status, v1.5.2
publication discrepancy) — without creating any tag, GitHub Release, or PyPI
publication.

## Changes Made

- README `folio graph` section: added `--scope` + `--hub-threshold` to the
  `path` synopsis and `--scope` to `affected`; documented forward-out-degree
  hub measurement, non-endpoint non-expansion, endpoint exemption, reverse
  suppression for `affected`, and hub id/fanout/hidden-candidate disclosure.
- CHANGELOG: v1.7.0 dated `2026-07-19` (temporary "unreleased/deferred" status
  block removed); `graph path` entry mentions bounded hub suppression; v1.6.0
  kept `Unreleased`/superseded.
- Closeout commits `41210b9` and `0564f11`; merged via PR #95.

## Key Decisions

- **v1.5.2 discrepancy resolved by live evidence, contradicting the premise:**
  v1.5.2 was successfully published (Actions run `29459682385`) and **is
  currently present on PyPI** (`pypi.org/pypi/folio-love/1.5.2/json` →
  `yanked: false`, both artifacts, project page HTTP 200). It is absent only
  from GitHub *Releases*, which is expected because `publish.yml` never creates
  Releases. No removal occurred; no "unresolved removal" was manufactured.
- **v1.7.0 dated 2026-07-19** per the intended release window; the `v1.7.0` tag
  must target the closeout merge commit and will auto-publish to PyPI.
- **v1.6.0 not tagged** (superseded/unreleased; folded into v1.7.0).

## Alternatives Considered

- Stating v1.5.2 as "successfully published but currently absent, reason for
  removal unresolved" (the task's fallback) — rejected: live PyPI evidence shows
  it is present and not yanked, so that framing would be inaccurate.
- Working in the OneDrive `stanza-prequel/stanza-folio` path named in the
  request — rejected again: it is a different repo (the corpus); the folio.love
  code repo is `/Users/Jonathan_Oh/Developer/folio.love`.

## Impacts

- Documentation-only; no runtime code, command behavior, or package version
  changed. v1.7.0 remains the current package version (1.7.0), now with accurate
  tag-ready release notes.

## Testing

- `git diff --check` clean; `tests/test_packaging.py` passed (version 1.7.0);
  README↔help reconciled; markdown link/anchor check clean (one pre-existing
  example placeholder unrelated); `scripts/llm-dev doctor` PASS; `ontos doctor`
  0 failed. CI on PR #95 (`pytest` 3.10 + 3.13) passed before merge.
