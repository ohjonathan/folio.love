---
id: log_20260706_llm-dev-framework-v2-0-0-adopter-upgrade
type: log
status: active
event_type: chore
source: codex
branch: main
created: 2026-07-06
concepts:
  - llm-dev-framework
  - adopter-upgrade
  - route-profile
  - capability-assessment
---

# llm-dev-framework v2.0.0 adopter upgrade

## Summary

Goal: pull the latest `llm-dev-framework` from GitHub, read the v2.0.0
upgrade materials, and make this adopter repo able to use the latest wrapper
and route/capability surfaces.

Updated the repo-local framework checkout from commit
`65750453ed5befb83ec50d67bd1a8ae21365c5f2` to tag `v2.0.0`
(`94f7a0b`). Refreshed the adopter wrapper from the v2 bundle, initialized the
v2 operator route profile, and smoke-tested representative new commands.

## Changes Made

- Ran Ontos activation before work; activation refreshed `Ontos_Context_Map.md`
  timestamps.
- Ran `scripts/llm-dev doctor` before planning implementation work, per
  AGENTS.md.
- Fetched framework tags and ran `scripts/llm-dev update --to latest`; this
  resolved to `v2.0.0`.
- Read `README.md`, top `CHANGELOG.md` v2.0.0 notes, the v2 home, route-planner
  proposal, goal-card notes, route-profile schema, and installer/wrapper
  surfaces.
- Ran `bash .llm-dev/framework/scripts/install-adopter.sh --target ...`
  without `--force` to refresh `scripts/llm-dev`, keep existing config, refresh
  the managed AGENTS block, and create `.llm-dev/routes.yaml`.
- Added llm-dev local-output ignore rules for `.llm-dev/*.env`,
  `.llm-dev/neuralwatt.env`, `.llm-dev/secrets.env`,
  `.llm-dev/capability-runs/`, and `.llm-dev/goal-cards/`.
- Added a narrow `forbidden_symbol_exemptions` entry to
  `frameworks/manifests/folio-watch-v1-4-0.yaml` so v1.11+ gate-preflight can
  scan runtime surfaces without tripping on the manifest's own declared
  key-like forbidden strings.
- Ran inventory-mode capability assessment; it wrote redacted reports under
  `docs/reports/model-capability/` and raw operator-local data under ignored
  `.llm-dev/capability-runs/`.

## Key Decisions

- Kept `.llm-dev/config.yaml` repo-relative and pinned `framework_ref:
  v2.0.0`.
- Initialized `.llm-dev/routes.yaml` conservatively for `claude`, `codex`, and
  `gemini` via the installer instead of hand-authoring AGY/OpenCode routes. The
  v2 docs frame route profiles as operator-owned policy, not lifecycle
  evidence.
- Did not migrate five old v0.6/v0.7-era manifests that fail the current
  manifest verifier. Their failures reflect historical pre-v1.2 shapes and
  one-family D.5 records; fixing them would require historical lifecycle
  migration rather than a framework upgrade.

## Alternatives Considered

- Manual wrapper copy from `.llm-dev/framework/scripts/llm-dev`: rejected in
  favor of the canonical installer refresh path.
- `install-adopter.sh --force`: avoided because the existing checkout and
  config were already correct after `update --to latest`; non-force refresh
  was lower-risk and preserved `manifest_dir: frameworks/manifests`.
- Hand-authored AGY/OpenCode route profile entries: deferred because the
  installer's validated first-run defaults are intentionally conservative and
  route profile policy should remain operator-owned.

## Impacts

- `scripts/llm-dev --help` now exposes the v2-era wrapper surface, including
  `verify-staging`, `re-adjudication`, `rebind-artifact`,
  `repair-redispatch`, `post-merge`, `review-chain`, `verify-live-docs`,
  `verify-authoring-constraints`, `verify-post-d6-scope`,
  `verify-handoff-base`, `strict-p3-commands`, `goal-card`, `review-seats`,
  `gate-preflight`, `lint-artifact`, `append-supplemental-review`,
  `capability assess`, and `generate-overlays`.
- `.llm-dev/routes.yaml` is now present and validates as the v2 operator route
  profile.
- Raw capability run data is ignored; redacted capability reports are visible
  for operator review.
- Known legacy manifest compatibility debt remains:
  `emission-time-rejection-v0-6-3`,
  `entity-merge-rejection-memory-v0-6-5`, `folio-digest-v0-7-0`,
  `proposal-lifecycle-rename-v0-6-1`, and `trust-gated-surfacing-v0-6-4`.

## Testing

- `ontos activate || python3 -m ontos activate` -> usable with warnings; loaded
  core docs.
- `scripts/llm-dev doctor` -> PASS before and after upgrade.
- `git -C .llm-dev/framework describe --tags --always --dirty` -> `v2.0.0`.
- `cmp -s scripts/llm-dev .llm-dev/framework/scripts/llm-dev` -> identical
  after installer refresh.
- `bash .llm-dev/framework/scripts/verify-route-profile.sh .llm-dev/routes.yaml`
  -> OK.
- `bash .llm-dev/framework/scripts/verify-schema.sh` -> OK.
- `bash .llm-dev/framework/scripts/verify-tokens.sh` -> OK with upstream warning
  that `<AUTHOR_RISK_LEVEL>` is defined but not referenced.
- `scripts/llm-dev goal-card verify --manifest
  .llm-dev/framework/manifest/example-manifest.yaml --max-chars 500
  --output-dir /tmp/folio-llm-dev-goal-cards` -> succeeded, persisted card due
  to length.
- `scripts/llm-dev capability assess --mode inventory` -> succeeded; no live
  paid probes run.
- `scripts/llm-dev verify frameworks/manifests/folio-watch-v1-4-0.yaml` -> PASS.
- `scripts/llm-dev gate-preflight frameworks/manifests/folio-watch-v1-4-0.yaml
  --category scope` -> PASS after adding the narrow manifest exemption.
- All adopter manifests with the new wrapper: 12 PASS, 5 legacy FAIL as listed
  above.
- `git diff --check` -> PASS.
