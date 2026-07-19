# Tier-4 Field Validation Session Log — Relation-Capture Operations

Chronological log of the disposable-corpus field-validation run. Aliases only
(`C##`/`E##`/`D####`/`A##`). Exact commands are shown with real ids replaced by
aliases; exit codes are the actual observed values.

## Phase 0 — Isolation & integrity snapshot

1. Confirmed the authorized corpus `[AUTHORIZED_LOCAL_CORPUS]` is readable
   (Full Disk Access granted); found no symlinks in the corpus.
2. Computed a pre-run integrity snapshot: sha256 of every file → **1213 files**.
3. Copied the corpus into a fresh `/private/tmp` directory (`[DISPOSABLE_COPY]`),
   ignoring `.DS_Store`. Real copy (`shutil.copytree`, `symlinks=False`).
4. Proved the copy is safe: **0 symlinks**, **0 files resolving back into the
   original** (every copy file's realpath is inside the copy).
5. Wrote a copy-local `folio.yaml` with an absolute `library_root` pointing at
   the copy's library. Loaded the copy registry: 145 docs, 6 `(client,
   engagement)` groups; selected `C01/E01` (69 docs, largest same-client
   engagement). Recorded a different-client doc `D9101` for the cross-client
   check; no same-client second engagement present.

## Phase 1 — Managed document creation (init)

| # | Command (aliased) | exit |
|---|-------------------|------|
| 1 | `analysis init synthesis --title … --client C01 --engagement E01 --draws-from D0001 --depends-on D0002 --json` → created `A01` | 0 |
| 2 | `analysis init hypothesis --title … --client C01 --engagement E01 --draws-from D0001 --draws-from D0003 --json` → created `A02` | 0 |
| 3 | `deliverable init deck --title … --client C01 --engagement E01 --draws-from A01 --draws-from A02 --json` → created `A03` | 0 |

Each created document was `review_status: flagged` with operator-authorship
receipts for its initialization relations (6 edges total).

## Phase 2 — Direct relation authoring (`links add`)

| # | Command (aliased) | exit | note |
|---|-------------------|------|------|
| 4 | `links add A01 D0004 --relation draws_from --reason … --include-flagged --json` | 0 | source flagged → opt-in |
| 5 | `links add A02 D0002 --relation depends_on --reason … --include-flagged` (human) | 0 | |
| 6 | `links add A03 D0001 --relation draws_from --reason … --include-flagged --json` | 0 | |
| 7 | `links add A03 D0001 --relation draws_from --reason again --include-flagged --json` | 0 | **idempotent → changed:false** |
| 8 | `links add A01 A02 --relation draws_from --reason x` (no opt-in) | 1 | `flagged_input_requires_opt_in` |
| 9 | `links add A01 A02 --relation draws_from --reason … --include-flagged --json` | 0 | flagged opt-in success |
| 10 | `links add A01 D9101 --relation draws_from --reason x --include-flagged` | 1 | `cross_client_forbidden` (no target metadata leaked) |

## Phase 3 — Removal, graph change, restore

| # | Command (aliased) | exit | note |
|---|-------------------|------|------|
| 11 | `links remove A01 D0004 --relation draws_from --reason … --json` | 0 | changed:true |
| 12 | `graph affected D0004 --scope C01/E01 --include-flagged --json` | 0 | **0 affected** (edge removed) |
| 13 | `links add A01 D0004 --relation draws_from --reason restore --include-flagged --json` | 0 | restored |
| 14 | `graph affected D0004 --scope C01/E01 --include-flagged --json` | 0 | **2 affected** (edge back) |

## Phase 4 — Graph read queries

| # | Command (aliased) | exit | note |
|---|-------------------|------|------|
| 15 | `graph explain A01 --scope C01/E01 --include-flagged --json` | 0 | 4 outgoing, all `operator_authored`; authorship keys `{authoring_source, relation, relationship_id, target_id}`; badges `[authored, flagged]`; `schema_version 1.1` |
| 16 | `graph explain A01 --scope C01/E01 --include-flagged` (human) | 0 | |
| 17 | `graph path A03 D0001 --scope C01/E01 --include-flagged --json` | 0 | path found, 2-hop representative path |
| 18 | `graph path A03 D0001 --scope C01/E01 --json` (default) | 0 | |
| 19 | `graph affected D0001 --scope C01/E01 --include-flagged --json` | 0 | **3 affected** |
| 20 | `graph affected D0001 --scope C01/E01 --json` (default) | 0 | **0 affected** (flagged excluded) |

## Phase 5 — Read-only proof

21–23. Hashed the disposable library, re-ran `explain` + `path` + `affected`
(`--include-flagged`), re-hashed → **library sha256 unchanged**; the graph
commands wrote nothing.

## Phase 6 — Integrity re-proof & cleanup

- Re-hashed the original corpus: **1213 files, byte-identical to the pre-run
  snapshot** — the original was not modified.
- Deleted the disposable copy, the in-memory alias map, and all raw command
  output from scratch. Nothing corpus-derived was staged or committed.

**Result:** all 23 steps returned their expected exit codes. Cross-engagement
authoring was not exercised on the corpus (no safe same-client second
engagement); it is covered by the automated suite.
