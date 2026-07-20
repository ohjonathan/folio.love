# Changelog

All notable changes to folio.love are documented here. The format loosely follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); folio crosses to v1.0.0 with
the `folio enrich diagnose` slice, which closes a roadmap-named, formerly-Tier-4-deferred
deliverable per parent enrich spec §7.7. Subsequent breaking changes follow standard semver.

## [Unreleased]

## [v1.8.0] — 2026-07-20

### Added

- **Operator-authored dependency-relation capture.** `folio links add` /
  `folio links remove` author and remove the canonical dependency relations
  `depends_on` / `draws_from` directly. Exact registered ids only (no fuzzy
  title matching for writes); a required non-empty `--reason`; cross-client
  additions always refused (with no target-metadata leakage); same-client
  cross-engagement via `--cross-engagement`; a flagged endpoint via
  `--include-flagged`. Adds are idempotent no-ops when the edge exists; removal
  is repair-capable (can strip a dangling or cross-scope edge). Mutations are
  library-lock-guarded, atomic, and rollback-safe (byte-identical library on any
  handled failure), preserve the Markdown body byte-for-byte, sort/dedupe
  canonical lists, sync the registry `modified` field, and recompute
  `_llm_metadata.graph.input_fingerprint`.
- **`folio deliverable init`** — create a source-less managed `deliverable`
  document (subtypes `deck` / `memo` / `model` / `recommendation`) with a DRAFT
  scaffold, `review_status: flagged` (`deliverable_requires_review`), default
  `authority: captured`, and optional operator-authored relations.
- **Truthful operator-authorship provenance.** New
  `_llm_metadata.links.authored_relationships` (authorship receipts) and
  `removed_relationships` (append-only removal receipts). No operator names,
  usernames, or other personal identity are stored; `relationship_id` is a
  stable content hash.
- Deterministic JSON envelopes (`schema_version` `1.0`, keys
  `schema_version`/`command`/`ok`/`result`/`error`) for `links.add`,
  `links.remove`, `analysis.init`, and `deliverable.init`.

### Changed

- **Graph JSON `schema_version` `1.0` → `1.1`** — a documented additive
  extension of the released v1.7 three-origin-class contract. Adds a fourth
  edge-origin class `operator_authored` (precedence: authorship receipt >
  digest aggregation > proposal promotion > legacy) and an identity-only
  `authorship` edge field surfaced through `graph explain` / `path` / `affected`
  (no timestamps, paths, PII, or rationale). All other envelope behavior is
  unchanged. Relations explicitly supplied to `analysis init` (including a
  digest subtype) are now truthfully `operator_authored`; edges auto-written by
  `folio digest` remain `digest_aggregation`.
- `folio analysis init` hardened: library locking, atomic rollback-safe
  document + registry creation, operator-authorship receipts for supplied
  relations, symlink-safe path containment, a `--json` envelope, and clearer
  relation-direction help. Existing CLI surface and `authority: analyzed`
  default are unchanged. Edges created by `analysis init` shift from
  `legacy_or_unattributed` to `operator_authored`.
- `folio links` group help now covers both direct relationship authoring and
  proposal review. `rebuild_registry` and `folio refresh` now recognize and skip
  source-less `deliverable` documents (parallel to analyses).

### Fixed

- **Converter diagram-retry now serializes its metadata refresh on the library
  lock.** `folio convert` diagram retries update per-slide sidecar notes, deck
  frontmatter review flags, and the matching `registry.json` review fields. That
  compound write now runs under the shared library lock — acquired **before**
  sidecar emission, so lock contention leaves the sidecars, deck frontmatter,
  and registry unchanged — re-reading the deck and registry *inside* the lock
  (so a concurrently authored, unrelated frontmatter change — canonical
  relations or `_llm_metadata` receipts — is preserved rather than clobbered
  from a stale snapshot), writing atomically through operation-owned unique temp
  files (preserving the deck's file mode and never removing a pre-existing file),
  and rolling the deck back to its exact prior bytes if the registry write fails.
  The Markdown body is preserved byte-for-byte, **including CRLF line endings**.
  Lock contention is reported as an operator-visible failure — leaving the
  sidecars, deck frontmatter, and registry unchanged — with no traceback. The
  expensive extraction/render/provider work stays outside the lock (image
  extraction and the diagram cache may already have been written, and are not
  part of the contention guarantee). Closes the known limitation recorded in the
  relation-capture spec (§7, "Lock discipline").
- Corrected the README's overstatement that `folio enrich` proposes all four
  relationships. `folio enrich` proposes only `supersedes` and `impacts`;
  `depends_on` / `draws_from` are operator-authored; `folio digest` writes its
  aggregation `draws_from` edges automatically.

### Migration / compatibility

- **Graph JSON `schema_version` `1.0` → `1.1` is additive and
  backward-compatible.** Every `1.0` field is unchanged; `1.1` only adds the
  fourth `operator_authored` edge-origin class and an identity-only `authorship`
  edge field on `graph explain` / `path` / `affected`. Consumers pinned to the
  `1.0` field shapes keep parsing `1.1` output unchanged; a consumer that
  switches on `origin_class` should add an `operator_authored` case. No data
  migration is required — the graph projection is rebuilt in memory on every
  invocation and no graph, cache, index, or sidecar is persisted.

### Notes

- v1.8.0 is a semver **minor** release: it adds public CLI commands
  (`folio links add` / `folio links remove`, `folio deliverable init`) and an
  additive graph JSON schema extension (`1.0` → `1.1`), with no breaking changes.
- No automatic LLM inference of `depends_on` / `draws_from` is added — these
  remain operator-authored. The historical v1.7.0 spec is unchanged; the
  relation-capture extension is documented in
  `docs/specs/folio_relation_capture_operations_spec.md`.

## [v1.7.0] — 2026-07-19

### Added

- Read-only document-graph query operations over canonical Folio state, each
  rebuilding a clean in-memory directed multi-edge projection on every
  invocation (no graph, cache, index, or sidecar is ever written):
  - `folio graph explain <id-or-title>` — complete one-hop incoming/outgoing
    canonical context (all six relations), with origin class, confirmation
    metadata, trust posture, traversal eligibility, and orphan/malformed/cycle
    diagnostics.
  - `folio graph path <source> <target>` — one deterministic shortest **directed**
    dependency path over `depends_on` + `draws_from`, with a bounded count of
    additional paths and bounded hub suppression: a non-endpoint node whose
    eligible forward out-degree meets `--hub-threshold` is disclosed (id, fanout,
    hidden candidates) but not expanded, so the threshold can change reachability;
    exact source/target endpoints are exempt. "No path" is a successful empty result.
  - `folio graph affected <id-or-title>` — bounded, relation-aware reverse
    dependency impact set with hub suppression and hidden-candidate disclosure.
- Active-engagement scope resolution (`--scope CLIENT/ENGAGEMENT`, then
  `folio.yaml` defaults, then the sole registry pair) with structured
  `scope_required` / `scope_not_found` / `scope_ambiguous` refusals. Cross-client
  traversal is impossible; `--cross-engagement` opts into same-client engagements.
- A deterministic high-severity `supersedes_cycle` finding in `folio graph doctor`.
- A stable graph-envelope JSON schema (`--json`, `schema_version` `1.0`) with
  byte-identical default output and stable domain error codes / exit codes
  (0 success incl. no-path/no-affected, 1 domain error, 2 Click validation).

### Notes

- Product-owner authorization (PR #89) proceeds with the approved document-graph
  direction while the Tier-4 traversal-demand signal remains **NOT EVALUATED**
  (Issue #92); this demand uncertainty is an accepted risk. The shipped tests
  prove behavioral correctness against 14 frozen scenarios — they do not prove
  market demand.

## [v1.6.0] — Unreleased

> Status (2026-07-19): merged to `main` (version-bump commit `49ef735`, via
> PR #88) but **never released as a distributable** — no `v1.6.0` git tag was
> cut, and because PyPI publishing is strictly tag-gated it was never published
> and no GitHub Release exists. The package version subsequently advanced to
> `1.7.0` (commit `c1b85f3`), folding v1.6.0's changes into the v1.7.0 release
> (dated 2026-07-19). A retroactive standalone `v1.6.0` tag is **not recommended** (it would
> publish a superseded version to PyPI out of order); whether to record a
> historical `v1.6.0` tag instead is a maintainer decision. This entry is
> retained for changelog completeness.

### Added

- `folio doctor [SOURCE_OR_DIRECTORY]` reports source, extraction, renderer,
  credential, gateway, model, fallback, and model-policy readiness through a
  stable `1.0` JSON envelope or human-readable `PASS|WARN|FAIL|SKIP` checks.
- `folio setup llm` safely configures a profile using hidden API-key input,
  an ignored mode-0600 `.folio.env`, bounded model validation, atomic writes,
  and explicit enterprise gateway routing.
- `--require-llm` is available on `convert`, `batch`, and transcript `ingest`
  for operators who want LLM readiness to be fatal instead of degraded.
- Top-level `env_file: .folio.env` support loads only names referenced by the
  selected route and keeps each profile's process/env-file credential cohort
  complete.

### Changed

- Plain `pip install folio-love` now installs `markitdown[pptx]>=0.1`, so PPTX
  text extraction is available without a separate optional install.
- Setup defaults use the dated model policy: Anthropic `claude-sonnet-5`,
  OpenAI `gpt-5.6-terra`, and Google `gemini-3.5-flash`. Explicit configured
  model IDs are never changed automatically. The policy distinguishes retired
  models from deprecated models approaching retirement, filters both from
  provider suggestions, and keeps all replacement guidance advisory.
- Anthropic requests omit unsupported sampling parameters for the dated
  post-Opus-4.6 model set, and the base dependency now requires
  `anthropic>=0.114.0` for explicit Sonnet 5 API support. Visible response text
  is collected without exposing or assuming the position of thinking blocks.
  The policy truthfully
  chains Anthropic's direct Sonnet 4-to-4.6 retirement hop to the current
  4.6-to-Sonnet-5 migration target.
- CLI conversion, batch, and transcript ingest perform one shared preflight
  before output. Optional LLM unavailability suppresses downstream provider
  calls and saves visibly flagged degraded output; strict mode creates no
  output.

### Fixed

- Batch conversion isolates missing, dangling, non-file, stat-failed, and
  unsupported glob matches before its one shared preflight, so a bad entry no
  longer aborts healthy files in the same batch.
- Anthropic model suggestions exclude every known retired or deprecated ID.
  The dated lifecycle table now also covers retired Opus 4 and deprecated
  Opus 4.1, while preserving configured IDs and official replacement guidance.
- Setup rejects every Unicode record terminator recognized by the env-file
  reader, preserves those boundaries while updating legacy files, and safely
  repairs duplicate tails produced by the previous writer without accepting
  ordinary duplicate selected keys.
- Doctor JSON now exposes an explicit `degraded` boolean derived from named
  LLM checks; CLI readiness logic no longer depends on positional check slices.

### Breaking

- A non-empty profile `base_url_env` is now required-if-present. If the named
  gateway variable is missing or invalid, Folio disables that LLM route and
  never silently sends its credential to the provider public endpoint.

### Migration

- The v1.5 example configuration showed `base_url_env` uncommented while
  describing its URL as optional. For a copied config, set the named variable
  in the same process or env-file credential cohort to keep gateway routing, or
  remove/comment `base_url_env` to intentionally select the public endpoint.
  `folio doctor` reports the exact variable and both safe remedies; `llm_mode`
  is authoritative for whether analysis will run.

### Security

- Explicit gateway configuration fails closed when its environment variable is
  missing or invalid; enterprise credentials never fall back to public SDK
  endpoints.
- Setup refuses symlinked or Git-tracked secret destinations, verifies the
  effective `/.folio.env` ignore rule, and never accepts an API key as a
  command-line option.

## [v1.5.2] — 2026-07-15

### Fixed

- **Dense interaction analysis now rejects every provider-truncated response
  (issues #83 and #84).** Single-pass, chunk, and reduce calls use the same strict
  contract: even parseable JSON is discarded when the provider reports
  truncation. Folio retries the same profile once at twice its configured budget
  (capped at 32768), then advances through configured fallback profiles using
  each provider's own budget.
- **Exhausted truncation is distinct from ordinary analysis failure.** If any
  truncation occurred and no profile completes, the saved interaction remains
  `llm_status: pending` and `review_status: flagged`, contains no partial
  findings, carries the `analysis_truncated` review flag, and renders an
  **Analysis Truncated** warning. Missing credentials, provider failures, empty
  input, and ordinary malformed responses continue to use
  `analysis_unavailable`.

### Added

- **Configurable `providers.<name>.interaction_max_tokens`.** The response budget
  for interaction-ingest analysis defaults to `8192` and is validated as an
  integer from `1` through `32768`. The limit is provider-specific, so fallback
  profiles do not inherit a primary provider's budget.
- **Truncation and escalation are observable.** Ingest execution metadata records
  whether truncation occurred, whether a larger-budget retry was attempted and
  succeeded, and the requested/final token budgets. CLI output now says
  `analysis truncated` for this failure class instead of conflating it with an
  unavailable analyzer.

## [v1.5.1] — 2026-06-25

### Changed

- **Release alignment maintenance.** Published the post-`v1.5.0` repository
  maintenance state under a patch version so GitHub tags, package metadata, and
  PyPI latest-version discovery no longer point only at the earlier `v1.5.0`
  release line.
- Archived the `v1.5.0` release-publish record and the
  `folio-latest-model-policy-v1-6-0` llm-dev lifecycle scaffold in the release
  history.

### Notes

- No runtime CLI behavior changes are included relative to `v1.5.0`.
- This release does **not** ship the pending latest-model policy feature. That
  `v1.6.0` work remains in llm-dev lifecycle planning/review before runtime
  implementation.

## [v1.5.0] — 2026-06-04

### Added

- **Slide-scoped diagram retries (issue #76).** `folio convert` gains
  `--diagrams-only`, `--slides 35,36,39`, `--retry-failed-diagrams`, and
  `--retry-review-required-diagrams`. These dispatch to a new surgical
  `FolioConverter.convert_diagrams()` path that re-extracts only the targeted
  diagram slides, refreshes their standalone note sidecars, and updates the deck
  frontmatter's diagram review flags and registry entry in place — without
  re-running Pass 1/Pass 2 or rewriting the deck body. Candidates are detected
  from sidecar metadata (`pass_a_parse_outcome: provider_failure`,
  `review_required: true`).
- **`concept-map` and `process` are first-class diagram types (issue #76).**
  They no longer abstain; their node/edge structure renders as Mermaid plus a new
  **Structured Inventory** section (zones/lanes, stages, decisions, callouts)
  derived from the graph, emitted even when Mermaid is unavailable. "Cannot
  render Mermaid" is now distinct from "cannot extract structure" (only the
  latter abstains).
- **Diagram provider-failure resilience (issue #76).** Pass A retries once with
  a reduced single-image payload before declaring a provider failure, and each
  run ends with a `Diagram retry candidates:` summary suggesting the matching
  `--retry-*` command. Successful diagram work persists to
  `.analysis_cache_diagram_*.json` even on `--no-cache` runs so later retries are
  surgical.

### Fixed

- **VTT/SRT analysis timestamps are normalized (issue #75).** Timestamps in
  extracted claims, data points, decisions, open questions, action items, and
  notable quotes are canonicalized to `HH:MM:SS.mmm` (or
  `HH:MM:SS.mmm - HH:MM:SS.mmm` ranges) by a new shared
  `folio.pipeline.timestamps.canonicalize_timestamp` helper, applied both to
  VTT/SRT cue normalization and to LLM-extracted timestamp fields. Unambiguously
  malformed values such as `04:21:900` or `01:20:49:519` (a colon before the
  milliseconds) are repaired; values that cannot be repaired safely — e.g. the
  inverted range `03:03:03.650 - 03:18:819` — are dropped and the finding is
  flagged `timestamp_review` for manual review instead of emitting invalid data.
  Plain `.txt`/`.md` ingest behavior is unchanged.

## [v1.4.0] — 2026-05-12

First PyPI release since `v0.6.4`. This release publishes the already-documented
`v0.6.5` through `v1.0.0` work plus the May 2026 GitHub-issue closeout slices.

### Added

- **Transcript ingest for VTT and SRT.** `folio ingest` now accepts `.vtt` and
  `.srt` transcript sources, normalizes caption headers, cue numbers, cue
  settings, timestamps, caption markup, and speaker labels, and preserves the
  degraded-analysis behavior when LLM analysis is unavailable.
- **Action items and deterministic speaker analytics for interaction notes.**
  Interaction analysis now includes `action_items` with `element_type: action`,
  `owner`, and `due` metadata; renders action-like sections as `Next Steps` or
  `Action Items` by subtype; computes speaker counts/shares/durations
  deterministically; and exposes speaker summaries in frontmatter, markdown,
  and registry summaries.
- **Document-oriented DOCX conversion.** `folio convert` accepts `.docx` inputs
  through a document-oriented MarkItDown path, skips slide image extraction,
  writes one evidence note with full document text, emits `source_type:
  document`, and keeps `slide_count: 1` only for compatibility with existing
  evidence consumers.
- **Config defaults and derivation.** `folio.yaml` supports `defaults` and
  `defaults.derive`; metadata resolution now follows CLI flag, derivation,
  defaults, then error. Ingest date/type arguments are optional at the Click
  layer when they can be resolved after config/default derivation.
- **Correspondence ingest.** New `folio ingest-email <path.eml>` command and
  `.eml` routing through `folio ingest <path.eml> --type email_thread`. Email
  ingest emits `type: correspondence`, parses headers, messages, attachments,
  and `message_ids`, uses Message-ID overlap for continuation/versioning, and
  supports `--as-new-entry` to override continuation detection.
- **Watch/drop-zone ingest.** New `folio watch <dir> [--once] [--dry-run]
  [--quiet]` command routes by extension, waits for stable file size, processes
  serially, archives successful source files, and quarantines failures under
  `_failed/`.
- **Strict-P3 release evidence.** The repository now carries the strict-P3
  llm-dev adopter surface and validation artifacts for the GitHub issue
  closeout rerun.

### Fixed

- Closed GitHub issues `#56`, `#61`, `#62`, `#63`, `#64`, `#69`, `#70`, and
  `#71` with split strict-P3 lifecycle evidence.
- Preserved PR `#50` log archival state and verified the VTT/SRT transcript
  implementation from PR `#73`.

## [v1.0.0] — 2026-04-17

### Added

- **`folio enrich diagnose [SCOPE] [--json] [--limit N]`** — new read-only diagnostic subcommand under the `enrich` group. Identifies registry-managed evidence and interaction notes whose managed sections cannot be safely updated by `folio enrich`. Surfaces the (disposition, reason) tuples computed by the existing `_determine_disposition` predicate as six stable finding codes (`frontmatter_unreadable`, `managed_sections_unidentified`, `protected_by_curation_level`, `protected_by_review_status`, `managed_body_conflict`, `enrich_status_stale`) with deterministic severity (error/warning/info). Sorted three-level: `(severity_rank desc, code asc, subject_id asc)` — within a severity tier, findings group by code. Trust-annotated per finding (annotation-only — no default exclusion of flagged notes, no `--include-flagged` flag); `[flagged]` marker rendered INSIDE the severity bracket per graph-doctor parity. Fresh JSON envelope at `schema_version: "1.0"` with seven top-level keys: `schema_version`, `command`, `scope`, `limit`, `findings`, `summary`, `truncated`. Each finding carries the parent §7.7 fixed schema (5 keys: `code`, `severity`, `subject_id`, `detail`, `recommended_action`) plus an additive `trust_status` key.
- **First slice of Tier-4 Roadmap row #4 (Graph quality layer), sub-item A.** Sub-items B (trust-aware graph behavior across Tier-4 surfaces) and C (relation-schema validation) are explicit non-goals reserved for follow-on slices. Strict firewall against sub-item B enforced by manifest gates G-scope-5 / G-scope-6 / G-scope-7 (no `derive_trust_status` import, no `--include-flagged` in marker-bounded diagnose CLI block, no `--include-flagged` in `folio enrich diagnose --help` output).
- **Enrich → diagnose breadcrumb.** When `folio enrich [scope]` returns a result with `result.protected + result.conflicted > 0`, the CLI emits `Tip: run 'folio enrich diagnose <scope>' to see why these notes stalled.` Closes the discovery path for new operators (PROD-SF-006).
- **`ScopeResolutionError`** exported by `folio.enrich`. Raised by `diagnose_notes` (and indirectly by `_resolve_scope_or_raise`) when a non-None scope matches no registered evidence/interaction deck OR when registry.json is corrupt. CLI catches and exits 1 — honors parent §7.7 fatal-on-invalid-scope semantics.

### Changed

- **`folio enrich`** is now a `@cli.group(cls=ScopeOrCommandGroup, invoke_without_command=True)` with a hidden `--scope` option (mirrors the digest precedent). Existing `folio enrich [scope] [--dry-run] [--llm-profile P] [--force]` invocation continues to work unchanged. Option-before-scope forms (`folio enrich --dry-run ClientA`, `--llm-profile X ClientA`, `--force ClientA`) are now supported via the v1.2 `ScopeOrCommandGroup.parse_args` extension (value-aware walk that handles option-with-value pairs). Subcommand routing (e.g., `folio enrich diagnose ClientA`) is preserved via the v1.3 `saw_subcommand` flag (subcommand args pass through verbatim — no `--scope` rewrite).
- **`ScopeOrCommandGroup.parse_args`** in `folio/cli.py:27-99` is extended (additive — no breaking changes to existing siblings `digest`, `synthesize`, `search`). The extension makes option-before-scope forms work for ALL group consumers, not just enrich.

### Operator notes

- `folio enrich diagnose` is read-only — never writes notes, frontmatter, or registry.
- A scope that matches no registered deck is treated as fatal (exit 1). This is intentional: a typo on a diagnostic command should surface the typo, not silently report "everything is healthy."
- For flagged-note enumeration (not flagged-note diagnosis), use the slice-4 discovery surfaces (`folio links review --include-flagged`, etc.) — diagnose is a diagnostic surface, not a discovery surface.
- The `enrich diagnose` subcommand's `<scope>` is a positional arg; the parent `enrich` group accepts a hidden `--scope` option. This asymmetry exists because `ScopeOrCommandGroup` rewrites bare positional tokens into `--scope X` for the group, but subcommand args pass through verbatim (v1.3 `saw_subcommand` extension).

### Carry-forwards

- `folio status --flagged` (or equivalent flagged-note enumeration surface) — diagnose explicitly does NOT enumerate flagged notes (only annotates them on findings); the right surface for flagged enumeration is a follow-on slice.
- `folio demote` / `folio unflag` remediation commands — diagnose's recommended_action text currently points operators at manual frontmatter editing because no command path exists today. Future v1.x slices may add these surfaces.
- `summary.by_code_unfiltered` envelope key — additive minor-bump candidate when `--limit` truncates and operators want library-census counts.
- Parent enrich spec §7.7 wording amendment ("fixed schema" → "minimum schema") to formally authorize the additive `trust_status` per-finding key. Tracked as a doc-maintenance pass.

## [v0.9.0] — 2026-04-17

### Added

- **`folio search QUERY [--scope SCOPE] [--producer P] [--include-flagged] [--json] [--limit N]`** — new top-level command. Read-only search lens over the pending relationship-proposal queue (§5 shared contract). QUERY is matched case-insensitively against six text fields on each pending proposal: `source_id`, `target_id`, `relation`, `producer`, `reason_summary`, and any element of `evidence_bundle`. Matching uses `unicodedata.normalize("NFC", s).casefold()` + substring — no regex, no ranking, no semantic search. QUERY is required and must contain at least one non-whitespace character (exit 2 otherwise). `--scope` resolves to a registered document ID, engagement subtree, or library-wide when `-` or omitted. `--producer` applies exact case-sensitive match. Regex, ranking, semantic/embedding search, `--relation` / `--lifecycle` filters, and multi-lifecycle scope are deferred to v0.9.1+. Third and final sub-slice of Shipping Plan §15.6 (shared-consumer expansion); sub-slices 1 (`folio graph` v0.7.1, PR #60) and 2 (`folio synthesize` v0.8.0, PR #65) preceded this one.
- **Shared-consumer invariant at N=3.** `folio.search`, `folio.graph`, and `folio.synthesize` all call `folio.tracking.trust.derive_trust_status` (identity-checked in `tests/test_trust.py::TestSharedConsumerInvariant`). Proves the shared-consumer pattern holds at three surfaces — closes §15.6 and completes Slice 6b.

### Changed

- **Shared payload-level `--json` envelope: first minor-version bump from `schema_version: "1.0"` to `schema_version: "1.1"`** via the addition of a `query` top-level key. This exercises the versioning policy from v0.8.0 synthesize §3.3 ("Producers MUST bump minor when adding a top-level key; consumers MUST tolerate unknown keys at the same major version") in production for the first time. `folio synthesize --json` remains at `schema_version: "1.0"` — envelope stays 6 top-level keys until synthesize adds a top-level key of its own. `folio graph doctor --json` remains at its pre-envelope state; migration to the shared envelope is a follow-up slice.

### Operator notes

- QUERY matching includes `relation`, so `folio search draws_from` will match every draws_from-typed proposal in scope (~1/6 of a typical pending queue). Use `--scope ENGAGEMENT` to narrow.
- **`--producer` is case-sensitive exact match** — the only case-sensitive flag in the search command (QUERY itself is case-insensitive via casefold). `folio search foo --producer Enrich` (mixed-case) prints a hint listing the observed producer names among QUERY matches; the hint fires only when QUERY matched at least one view. When QUERY matches zero and `--producer` is set, the normal "No matches" breadcrumb fires instead (DCB-1 closure; prevents the misleading "no proposals in scope" message when the scope actually has proposals).
- Missing `registry.json` yields zero results with a next-action breadcrumb (no error surface).
- Invalid `--scope` exits 1 with a suggestion to run `folio graph status` or inspect `<library>/registry.json` for valid document IDs.

### Contract scaffolding

- QUERY normalization helper `_normalize_search_text(value) -> Optional[str]` in `folio.search` handles non-string/None/empty/whitespace gracefully; applies NFC + casefold to strings. Used for both QUERY and field-value normalization. Contract is total — no crash on malformed frontmatter.
- Envelope `--json` top-level key set at v0.9.0: `{schema_version, command, scope, query, trust_override_active, excluded_flagged_count, findings}`. Finding shape unchanged from synthesize v0.8.0 (11 §5 shared-contract keys + `proposal_id` + `relation` + `flagged_inputs`).

## [v0.8.0] — 2026-04-17

### Added

- **`folio synthesize [SCOPE]`** — new top-level command. Structural
  synthesis report of §5 proposal-linked cross-references in a scope.
  `SCOPE` resolves to a registered document ID, an engagement subtree
  (matching `markdown_path` or `deck_dir`), or library-wide when `-`,
  empty string, or omitted. Invalid scope exits with code 1 and a
  stderr error message.
  Read-only: no LLM calls, no registry mutations, no new doc artifacts.
  This is the second sub-slice of Shipping Plan §15.6 (shared-consumer
  expansion); sub-slice 1 (`folio graph` generalized proposals, v0.7.1)
  shipped at PR #60. Narrative synthesis (LLM-backed) is planned for a
  future version; v0.8.0 surfaces the shared proposal contract
  structurally so operators can audit proposal flow across a scope.
- **`folio synthesize --json`** — shared payload-level envelope with
  `schema_version: "1.0"`, `command: "synthesize"`, `scope` (null for
  library-wide), `trust_override_active`, `excluded_flagged_count`,
  `findings`. Each finding carries all 11 parent §5 shared-contract
  keys matching graph v0.7.1, plus `proposal_id` and `relation`.
- **`folio synthesize --include-flagged`** — parent §11 trust-override
  for flagged source/target inputs. Envelope `trust_override_active`
  mirrors the flag; stdout shows "Trust override active" annotation.
- **`folio synthesize --limit N`** — caps findings list (default
  unbounded; must be ≥ 0 per `click.IntRange`). `excluded_flagged_count`
  reflects full upstream exclusion, not the post-limit slice. When
  `--limit` truncates, stdout prints a `(limited to N of M total)`
  footer; the envelope's `findings_truncated` flag is deferred to
  v0.8.1 with a `schema_version` bump.
- Zero-findings + zero-exclusions case prints a `Next: check that the
  scope resolves, or run \`folio ingest\` / \`folio enrich\`…`
  diagnostic breadcrumb so operators can distinguish empty-scope from
  producers-haven't-run (parent §11 rule 5 purposive honoring).
- Each finding in the `--json` envelope carries `flagged_inputs`
  (a list of `"source"` / `"target"`) so auditors running with
  `--include-flagged` can tell which document triggered the flag.
  Stdout renders this as `[flagged: source]`, `[flagged: target]`,
  or `[flagged: source+target]`.
- Shared trust-posture helper `folio.tracking.trust.derive_trust_status`
  (promoted from `folio.graph._derive_trust_status` in Phase 0 commit
  `831a741`). Both `folio graph doctor` and `folio synthesize` call
  the same function object, proving shared-consumer uniformity per
  parent §12.

### Breaking

- None. The shared envelope is NEW with synthesize — no existing
  consumers to migrate.

### Known gaps / planned follow-ups

- **Graph envelope migration** — `folio graph doctor --json` still
  emits the v0.7.1 shape without the `schema_version`/`command`
  envelope wrap. Follow-up slice will migrate graph to the shared
  envelope. Until then, graph is the divergent surface.
- **LLM-backed narrative synthesis** — deferred to v0.8.1.
- **`schema_gate_result` on synthesize findings** — v0.8.0 emits
  literal `null` on every finding; synthesize is surface-time only
  and does NOT compute gate rules (graph does, at its renderer).
  Follow-up may lift gate computation into the shared collector.
- **`input_fingerprint`** continues as legacy `basis_fingerprint`
  alias pending a parallel parent-§7 revision workstream.
- **`findings_truncated: bool`** envelope key (when `--limit` caps)
  is reserved for v0.8.1 with a `schema_version` bump to `"1.1"`.

## [v0.7.1] — 2026-04-16

### Breaking

- **`folio graph doctor --json`**: `pending_relationship_proposal` findings now
  carry `subject_id: null` per parent §5 semantics. The proposal identifier
  previously stored under `subject_id` is now exposed under a new top-level
  `proposal_id` key. Consumers that read `subject_id` for the proposal ID MUST
  switch to `proposal_id`. The default CLI stdout rendering is preserved
  (proposal ID still visible to operators running `folio graph doctor`).

### Added

- `folio graph doctor` findings for `pending_relationship_proposal` now carry
  the §5 shared-proposal-contract fields: `proposal_type`, `source_id`,
  `target_id`, `evidence_bundle`, `reason_summary`, `trust_status`,
  `schema_gate_result`, `producer`, `input_fingerprint`, `lifecycle_state`,
  plus the new `proposal_id` key (see "Breaking" above). Non-proposal findings
  are unchanged.
- `folio graph doctor` now emits a minimal `schema_gate_result` for
  relationship proposals (today-computable rules: `target_registered`,
  `supported_relation`). Default stdout annotates failures as
  `[schema-gate: <rule>]`.
- `folio graph doctor` default stdout annotates `[flagged]` for proposals
  whose source or target document has `review_status: flagged`.
- `folio graph doctor --include-flagged` — parity with `folio links`; surface
  proposals whose source or target document is flagged.
- `recommended_action` on pending-proposal findings now varies by
  `trust_status` and `schema_gate_result` (four variants: baseline, flagged,
  target-missing, unsupported-relation) instead of a single static message.

### Known gaps

- `input_fingerprint` is surfaced as a legacy `basis_fingerprint` alias
  pending a future parent-spec §7 revision; the full §7 contract (normalized
  claim identity + relation kind + producer identity) is not yet satisfied.
- Full `evidence_bundle` rendering in default stdout (1–3 locator lines per
  finding) is deferred to sub-slice 2+ of the Shipping Plan §15.6 expansion
  (`folio synthesize` v0.8.0).
- Payload-level `schema_version` field on `folio graph doctor --json` is
  deferred to sub-slice 2+ (`--json` envelope redesign scope).
- Schema-gate `target_registered` rule checks registry deck-ID membership
  only; archived / deprecated / non-deck target validity is deferred to
  validation-track follow-up slices per parent §13.
- Schema-gate `supported_relation` rule is **forward-compat today**: the
  current producer path filters unsupported relations at
  `folio/links.py:191` before `graph_doctor` sees them, so operators
  won't encounter a `[schema-gate: supported_relation]` annotation in
  v0.7.1. The rule is in place for future `proposal_type` producers that
  emit via a different path (e.g., diagram-archetype proposals in
  validation-track follow-ups).

## [v0.7.0] — 2026-04-16

### Added
- **`folio digest` command** — first implementation of the Tier 4 digest cluster
  (`docs/specs/tier4_digest_design_spec.md` rev 4 + `docs/specs/v0.7.0_folio_digest_spec.md`
  v1.2). Generates daily and weekly synthesis digests for one engagement scope.
- `folio digest <scope>` — daily digest from the day's eligible evidence and
  interaction notes. `--date YYYY-MM-DD` for non-current days; `--include-flagged`
  to widen the predicate to source-backed inputs whose `review_status` is `flagged`
  (daily mode only; no-op in `--week`).
- `folio digest <scope> --week` — weekly digest assembled from existing daily
  digests in the requested ISO week.
- `--llm-profile` override for routing.digest.
- Output path: `<engagement-root>/analysis/digests/<digest-id>/<digest-id>.md`,
  ID `{client}_{engagement-short}_analysis_{period-compact}_{label}`.
- Source-less `analysis` registry entries (omits `source`, `source_hash`, etc.;
  carries `subtype: digest`, `digest_period`, `digest_type`, `draws_from`,
  `review_status: flagged`, `review_flags: [synthesis_requires_review]`).
- Programmatic `## Trust Notes` and `## Documents Drawn From` / `## Daily Digests
  Drawn From` rendering — never trusted to the LLM, deterministic audit trail.
- `folio.digest.generate_daily_digest` and `folio.digest.generate_weekly_digest`
  public API; `DigestResult`, `DigestFlaggedCounts`, `DailyInputSelection` dataclasses.
- 50+ tests (`tests/test_digest.py` + `tests/test_cli_digest.py`) covering the
  predicate, identity, atomicity, registry contract, retry policy, fence-aware
  heading detection, AST-based forbidden-symbol scan, and the registry-compatibility
  canaries (status, scan, refresh, enrich, rebuild_registry).

### Changed
- `cli.refresh` skipped-analysis message is now subtype-aware: digest rows
  receive `↷ <id>: skipping digest (source-less); rerun \`folio digest\` instead`,
  preserving the prior generic message for non-digest analysis subtypes.

### Notes
- Digest mutations are serialized via the existing `library_lock(library_root,
  "digest")` to prevent concurrent rerun races.
- Validation retry: missing/duplicate LLM-owned section triggers one corrective
  re-prompt before failing per spec §11. Transient-error retry (timeout, rate-limit)
  is deferred to a follow-up slice.
- Deferred from this slice: `--steerco`, watcher/automatic trigger, cross-engagement
  scope, digest-generated relationship suggestions, manual-edit preservation across
  rerun (see §14 carry-forwards).
## [v0.6.5] — 2026-04-16

### Added
- **Entity-merge rejection memory.** `folio entities suggest-merges` now
  filters rejected merge candidates via a per-pair `basis_fingerprint`
  stored in `entities.json`'s new `rejected_merges` key. `folio graph doctor`
  and `folio graph status` both honor the same filter. Suggestions revive
  when entity aliases change enough to shift the fingerprint (e.g., new
  alias adds a new heuristic signal). Output always discloses suppression
  count and a total-rejections-recorded line.
- **New `folio entities reject-merge <left> <right>` command.** Persists a
  rejection record keyed on the sorted pair + current basis_fingerprint.
  Locked via `library_lock` against concurrent registry mutations.

### Changed
- **`folio graph status` label change.** `Duplicate person candidates:`
  renamed to `Reviewable duplicate person candidates:` to disclose that
  the count now reflects only candidates not yet dismissed by rejection
  memory. Scripts scraping the prior label need to update.
- `entities.json` schema gains top-level `rejected_merges: []` key.
  Backward-compatible in both directions: pre-v0.6.5 readers preserve the
  key via `save()` write-through; pre-v0.6.5 writers emit files that
  v0.6.5 readers load cleanly (key defaulted to `[]`). `_schema_version`
  is NOT bumped (stays at `1`).
  Spec: `docs/specs/v0.6.5_entity_merge_rejection_memory_spec.md`.
## [v0.6.4] — 2026-04-15

### Added
- **Trust-gated surfacing** for the `folio links` command family (§11 of the
  Tier 4 proposal). Proposals whose source or target document has
  `review_status: flagged` are excluded from `folio links review`,
  `folio links status`, and bulk mutations by default.
- `--include-flagged` flag on `folio links review`, `status`, `confirm`,
  `reject`, `confirm-doc`, and `reject-doc` — operator opt-in to see or act
  on flagged-input proposals. Flagged proposals surfaced under the flag carry
  a `(flagged: source|target|source, target)` trust-posture tag.
- `folio links status` output gains a `Flagged Excluded` column and footer
  total. Rows are emitted for sources that have only flagged-excluded
  proposals (no silent omission).
- Silent-empty disclosure on `folio links review` when the queue is empty
  only because flagged inputs were filtered.
- `folio links confirm-doc` / `reject-doc` print a diagnostic when 0
  proposals were acted on but flagged exclusions exist.

### Changed
- **Return-type migration:** `collect_pending_relationship_proposals` now
  returns `tuple[list[RelationshipProposalView], SuppressionCounts]` (was
  `dict[str, int]`). `SuppressionCounts` has `.rejection_memory: dict[str, int]`
  and `.flagged_input: int`. Prevents producer-name collision with a sentinel
  dict key.
- `relationship_status_summary` returns
  `tuple[list[RelationshipStatusRow], int]` where the `int` is the total
  flagged-excluded count across the scope.
- `RelationshipStatusRow` gains `flagged_excluded: int = 0`.
- `RelationshipProposalView` gains `flagged_inputs: list[str]` (empty when
  neither source nor target is flagged).
- `confirm_doc` / `reject_doc` return `tuple[int, int]` (`acted`,
  `flagged_excluded`).
- `_find_pending_view`, `confirm_proposal`, `reject_proposal` gain
  `include_flagged: bool` keyword-only parameter for consent propagation.

### Fixed
- **Target trust-state staleness (CB-1):** target `review_status` is now
  read from the target document's frontmatter, not the registry snapshot.
  Registry state can lag behind frontmatter edits; reading frontmatter
  directly closes the bypass path where a flagged target was still
  surfaced as default-reviewable between syncs.

## [v0.6.3] — 2026-04-15

### Changed
- **Emission-time rejection memory:** proposals matching a previously
  rejected `basis_fingerprint` are now marked `lifecycle_state: "suppressed"`
  at enrichment time instead of being silently dropped. Suppressed proposals
  are preserved in frontmatter for audit trail.
- **Queue-cap enforcement:** per §9.1, no producer may hold more than 20
  proposals in `lifecycle_state: "queued"` per library. Excess proposals
  are marked `"suppressed"`. Tie-breaking: high-confidence first, then
  emission order.

### Fixed
- **Rejected-proposal preservation:** operator rejections
  (`folio links reject`) now survive re-enrichment. Previously, rejected
  entries were lost when `_llm_metadata.enrich` was rebuilt on the next
  enrich run.

### Added
- `suppression_counts` field in `_llm_metadata.enrich.axes.relationships`
  reports per-cause suppression totals (keys: `rejection_memory`,
  `queue_cap`).

## [v0.6.2] — 2026-04-15

### Changed
- **Provenance proposal schema rename:** `ProvenanceProposal.status` →
  `lifecycle_state`, same mapping as v0.6.1 relationship proposals.
  `stale_pending` value preserved (provenance-specific).
  **No operator action required.** Spec:
  `docs/specs/v0.6.2_provenance_lifecycle_rename_spec.md`.

## [v0.6.1] — 2026-04-15

### Changed
- **Proposal schema rename:** relationship proposal `status` field renamed to
  `lifecycle_state`. Values: `pending_human_confirmation` → `queued`;
  `rejected` unchanged; new enum members `accepted`, `suppressed`, `stale`,
  `superseded` (reserved, no writers this release). `from_dict` reads legacy
  `status` transparently; `to_dict` emits only `lifecycle_state`. Raw-dict
  readers also handle both formats via fallback.
  **No operator action required** — backward-compatible reads handle old data
  automatically. Spec: `docs/specs/v0.6.1_proposal_lifecycle_rename_spec.md`.

## [v0.6.0] — 2026-04-15

### Added
- **Rejection memory for relationship proposals.** `folio links review` now filters out
  pending proposals whose `(source_id, target_id, relation, basis_fingerprint)` matches an
  existing `status: rejected` entry in the same document's frontmatter. A previously-rejected
  proposal with a *different* `basis_fingerprint` surfaces with a `(revived — basis changed)`
  annotation so operators can distinguish genuine new suggestions from resurfacing noise.
  The output always renders a suppression-count disclosure line ("N proposals suppressed by
  rejection memory.") so the feature's state is observable. Spec:
  `docs/specs/v0.6.0_proposal_review_hardening_spec.md`.
- **Producer acceptance-rate diagnostic on `folio graph doctor`.** A new `### Producer
  acceptance rates` section renders per-producer accepted/rejected counts, cumulative
  acceptance rate, and status (`ok`, `low-acceptance (< 50%)`, or `warmup (< 10 reviewed)`).
  Diagnostic-only in v0.6.0 — the status column does NOT throttle surfacing. Computed at
  query time from existing frontmatter (rejections in
  `_llm_metadata.<producer>.axes.relationships.proposals`; acceptances in
  `_llm_metadata.links.confirmed_relationships`); no new persistence or timestamps required.

### Changed (BREAKING)
- **`folio graph doctor --json` output shape.** Previously: top-level JSON array of
  finding objects. Now: top-level object with keys `findings` (unchanged list content),
  `producer_acceptance_rates` (new array), and `producer_acceptance_rates_data_integrity`
  (new object with `missing_producer_count`). Consumers that parsed the top-level array
  must be updated to extract `findings` from the new top-level object. Rationale: the
  additional diagnostic data needed a first-class location; adding keys to a list output
  would have required stashing them in a magic "meta" entry. See
  `docs/specs/v0.6.0_proposal_review_hardening_spec.md` §7.

### Notes
- `collect_pending_relationship_proposals` return type changed from
  `list[RelationshipProposalView]` to `tuple[list[RelationshipProposalView], dict[str, int]]`.
  All internal callers updated in the same commit (`folio/links.py`, `folio/graph.py`,
  `folio/cli.py`). No external API consumers identified.

## [v0.5.2] — 2026-03-28

### Added
- `folio enrich` — post-hoc enrichment for tags, entity backfill, and
  LLM-proposed relationships (`supersedes`, `impacts`) surfaced under
  `_llm_metadata.enrich`.
- `## Related` section generation from canonical relationship frontmatter.
- `folio enrich diagnose` — read-only pre-run mutation-safety surface.
- `--dry-run` preview mode, idempotency markers, per-file skip behavior
  so reruns are safe.

## [v0.5.1] — 2026-03-23

### Added
- Entity registry (`entities.json`): canonical name store with type
  namespacing (person, department, system, process), aliases, and
  confirmation workflow.
- `folio entities` CLI: `list`, `show`, `import` (CSV), `confirm`, `reject`.
- CSV import for bulk org-chart loading — names, titles, departments,
  reporting relationships, client tags.
- Ingest-time entity resolution: exact-match and alias-match against
  confirmed entities during `folio ingest`.
- LLM soft-match proposals for unconfirmed entity candidates, flagged
  `needs_confirmation` for human review.

## [v0.5.0] — 2026-03-22

### Added
- `folio ingest` — interaction ingestion pipeline for `.txt` and `.md`
  transcripts.
- Interaction document type (`type: interaction`; subtypes:
  `client_meeting`, `expert_interview`, `internal_sync`,
  `partner_check_in`, `workshop`).
- Reviewability fields on interaction notes: `review_status`,
  `review_flags`, `extraction_confidence`, `grounding_summary`.
- Ingest-time entity extraction (people, departments, systems, processes)
  rendered as unresolved Obsidian wikilinks for later confirmation.
- Interaction registry integration: interaction entries tracked in
  `registry.json` alongside evidence documents.
- Re-ingest identity via `source_hash` to prevent duplicate notes on
  re-processing.
- Optional flags: `--client`, `--engagement`, `--participants`,
  `--duration-minutes`, `--source-recording`, `--title`, `--target`,
  `--llm-profile`.
