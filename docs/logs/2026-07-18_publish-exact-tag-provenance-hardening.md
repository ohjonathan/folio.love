---
id: log_20260718_publish-exact-tag-provenance-hardening
type: log
status: active
event_type: decision
source: claude-code
branch: agent/publish-exact-tag-provenance-hardening
created: '2026-07-18'
---

# publish-exact-tag-provenance-hardening

## Context

The `v1.7.0` PyPI release shipped with a **build-provenance mismatch**, and the
publish pipeline had no guard to prevent it recurring. Reverified sequence of events:

- **Tag target.** Annotated tag `v1.7.0` correctly targets the PR #95 merge commit
  `9aa805edc04b000960f1f89fe66a0b30aec5a3d1` (`git cat-file -t v1.7.0` → `tag`;
  `git rev-parse v1.7.0^{commit}` → `9aa805e…`).
- **First (tag-triggered) publish failed.** Run `29672730105` failed **during
  checkout** because the private-repository workflow lacked `contents: read`
  (`actions/checkout` cannot read a private repo without it).
- **Corrective commit.** `d8ac1e4124d317bcc5814860e434888f5f40cf1d` added
  `contents: read` and an empty `workflow_dispatch: {}` trigger. This is the
  current `origin/main` HEAD.
- **Manual publish succeeded from the wrong source.** Run `29672974580` then
  succeeded, but the empty `workflow_dispatch: {}` + a default `actions/checkout`
  built from `main` at `d8ac1e4` — **not** from the `v1.7.0` tag (`9aa805e`).
- **Provenance delta.** Tag target `9aa805e` vs. build source `d8ac1e4`: the two
  commits in between (`d079aa8` Ontos map/agents regen for the PR #95 closeout, and
  `d8ac1e4` the publish-workflow fix) changed **only** publishing infrastructure and
  Ontos documentation — not `folio/`, the package version (`1.7.0` in both trees),
  `README`, or any other packaged runtime input.
- **PyPI state.** `folio-love` `1.7.0` is live with a wheel + sdist, is not yanked,
  and is immutable — it must not be replaced.

**Root cause.** `publish.yml` never bound the build to a specific tag. With an
input-less `workflow_dispatch` and a default `actions/checkout` ref, a manual retry
silently built from the default branch instead of the release tag.

## Decision

1. **Accept a historical provenance exception for `v1.7.0`.** The published `1.7.0`
   artifacts were built from `d8ac1e4` rather than the tag target `9aa805e`. Because
   the intervening commits did not alter any packaged runtime input, the *runtime
   contents* are unaffected; only the *build commit* differs from the tag. The tag,
   the (absent) GitHub Release, and the immutable PyPI files are left **untouched** —
   no tag move/recreate/delete, no re-publish, no v1.7.1.

2. **Establish an exact-tag invariant for all future releases.** Harden
   `.github/workflows/publish.yml` so every automatic (tag-push) or manually-retried
   (`workflow_dispatch`) publication builds from exactly one existing version tag and
   fails before build/publish when the tag and `pyproject.toml` version disagree:
   - `workflow_dispatch` now requires a non-empty string input `tag`, **and the
     dispatch must itself be launched on that tag**: the resolver requires
     `github.ref_type == tag`, `github.ref == refs/tags/<input>`, and
     `github.ref_name == <input>` before checkout. A dispatch from `main`, another
     branch, or a different tag fails before checkout/build/publish. This is what
     binds the **ambient workflow/OIDC identity** (`github.ref`/`github.sha`, which
     PyPI publish attestations use) to the tag — not just the checked-out tree.
     Required invocation: `gh workflow run publish.yml --ref <tag> -f tag=<tag>`
     (the `--ref` tag and the `-f tag` input must be identical).
   - Both triggers resolve one canonical tag (push → pushed tag; dispatch → input),
     passed only as **data** via env vars / action inputs (never interpolated into
     shell); the bash pre-filter uses an anchored `[[ =~ ]]` match that also rejects
     newline injection into `GITHUB_OUTPUT`.
   - `actions/checkout` checks out the **immutable event commit `${{ github.sha }}`**,
     not the mutable tag name. Re-resolving `refs/tags/<name>` would reopen a race: a
     force-moved tag could yield a HEAD differing from the attested `github.sha`.
     `contents: read` is preserved for the private repo.
   - Immediately after checkout (and before Python setup / install / build / publish),
     a fail-closed step compares `git rev-parse HEAD` byte-for-byte with
     `${{ github.sha }}` (passed as quoted env data) and fails on any difference.
   - A new `.github/scripts/check_release_tag.py` reads the version from the
     **SHA-pinned checked-out tree's** `pyproject.toml` via stdlib `tomllib` and exits
     non-zero unless `resolved_tag == "v" + version`. It runs after the SHA check and
     before installing build tooling / building / invoking `pypa/gh-action-pypi-publish`.
   - Per-tag `concurrency` (`group: publish-<tag>`, `cancel-in-progress: false`)
     prevents simultaneous publication of the same tag without cancelling an
     in-progress run. Permissions stay least-privilege (`contents: read`,
     `id-token: write`); no environment name and no `skip-existing` were added.

## Rationale

- **Truthful record over rewrite.** PyPI files are immutable and the runtime is
  provably unaffected, so re-publishing or moving the tag would add risk and churn
  without correcting anything a consumer can observe. Documenting the exception is
  the honest, lowest-risk resolution.
- **Fail-closed, exact provenance going forward.** Reading the version from the
  *tagged tree* (not `main`) and requiring byte-exact `v` + version makes the tag the
  single source of truth for what gets built, and makes a `main`-vs-tag drift
  impossible to publish silently.
- **Orchestrator-led, proportionate scope.** This is a `.github/` CI change;
  `.github/` is in `forbidden_paths` of every product manifest and CI never runs
  llm-dev, so no deliverable manifest / strict-P3 lifecycle applies —
  `scripts/llm-dev doctor` (PASS) is the applicable verification.

## Consequences

- Future publications bind **all four** identities to one tag, in a chain that must
  agree end-to-end before build or publish:
  1. **tag-name / ref identity** — `github.ref_type == tag`, `github.ref == refs/tags/<tag>`,
     `github.ref_name == <tag>` (tag-push inherently; `workflow_dispatch` refused
     unless launched with `--ref <tag>` matching the `tag` input);
  2. **immutable event commit identity** — `github.sha`, captured when the event was
     created and constant for the run; `actions/checkout` builds this SHA, not the
     re-resolvable tag name;
  3. **checked-out commit identity** — `git rev-parse HEAD` is verified byte-for-byte
     equal to `github.sha` immediately after checkout;
  4. **package-version identity** — the SHA-pinned tree's `pyproject.toml` version must
     equal the validated tag minus its `v`.
  The invariant is: **ambient tag identity → captured `github.sha` → checked-out HEAD →
  `pyproject` version**. Provenance is only fully bound because all four agree; the PR #96
  commits added them in sequence (build inputs → ambient OIDC ref → immutable commit).
  A tag/version mismatch, a branch-like/empty/malformed input, a different-tag dispatch,
  a nonexistent tag, or a HEAD≠`github.sha` all fail before any build or upload.
- **Known limitation (fail-closed, intended):** because the guard executes from the
  checked-out tree, dispatching a tag cut *before* this change (e.g. `v1.7.0`, whose
  tree lacks `.github/scripts/check_release_tag.py` and whose workflow predates the
  `tag` input) cannot publish through this gate. Republishing pre-guard tags is out of
  scope and forbidden, so this is desirable.
- The residual tag-force-move race is eliminated *within a run* by pinning to
  `github.sha`; a durable tag-protection ruleset (blocking tag force-moves org-side)
  remains a recommended defense-in-depth outside this workflow's control.
- Pre-release tags must match the exact `pyproject` version string (no PEP 440
  normalization); this is the strictest, most auditable interpretation of "exact tag".
- `v1.7.0` remains unchanged: tag still targets `9aa805e`, PyPI `1.7.0` still present
  and not yanked, no GitHub Release created or altered.

## Testing

- New `tests/test_publish_workflow.py`: 41 tests — helper format/exact-match/exit-code
  unit tests, parsed structural workflow-contract assertions, and behavioural tests that
  execute the actual step shells: the resolver ref-identity gate (dispatch from
  `main`/other branch/wrong tag/empty input → fail; matching tag and tag-push → resolve
  `tag=v1.8.0`) and the post-checkout SHA verification (HEAD==`github.sha` → pass;
  mismatch → fail, run against a real throwaway git repo). Structural tests assert
  checkout uses `${{ github.sha }}` (no `refs/tags/` re-resolution) and the SHA-verify
  step runs immediately after checkout and before setup/install/build/publish.
  `tests/test_packaging.py` still passes. Full credential-free suite:
  **2535 passed, 5 skipped** (pre-existing environment skips).
- Guard exercised end-to-end as the workflow runs it: match → exit 0; mismatch,
  branch-like, and empty → exit 1 with `::error::` messages. Resolver ref-identity gate
  and SHA verification verified in bash.
- `python -c "yaml.safe_load(...)"` on both workflow files parses cleanly; `actionlint`
  not installed → skipped (no dependency added). `git diff --check` clean;
  `scripts/llm-dev doctor` PASS; `ontos doctor` 0 failed. No workflow was dispatched
  and nothing was published.
