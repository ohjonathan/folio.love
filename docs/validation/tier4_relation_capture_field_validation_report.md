# Tier-4 Field Validation Report — Relation-Capture Operations

> **Corrective-pass note (PR #97).** A later blocking review fixed five defects
> (missing/corrupt-registry handling, fail-closed target containment,
> transactional recovery, complete directory rollback, and D.5-artifact
> redaction) — see
> [`folio-relation-capture-operations/corrective_pass_pr97.md`](folio-relation-capture-operations/corrective_pass_pr97.md).
> This field validation exercised a **present, valid** registry with in-scope,
> non-symlinked targets, so none of the corrected code paths were on its command
> paths and its tested workflow behavior is unchanged; per the corrective-pass
> instruction it was **not** rerun and the source corpus was not re-accessed.

- **Deliverable:** folio-relation-capture-operations
- **Date:** 2026-07-19
- **Validator:** claude-opus (orchestrator)
- **Scope:** disposable-copy workflow/behavioral validation of `folio links
  add`/`remove`, `folio analysis init`, `folio deliverable init`, and
  `folio graph explain`/`path`/`affected` (operator_authored, schema 1.1).
- **Live LLM/provider calls:** 0 (all commands are deterministic, credential-free).
- **Confidentiality:** every real client, engagement, document id, title, and
  path is referenced only by a stable local alias (`C##` client, `E##`
  engagement, `D####` corpus document, `A##` document created during the run).
  No real ids, titles, paths, client/engagement names, PII, credentials, or an
  alias↔real map appear in this or any committed artifact. The alias map and all
  raw command output were held only in scratch outside git and deleted at
  completion.

## Safety protocol result

| Check | Result |
|-------|--------|
| Pre-run integrity snapshot of the original corpus | 1213 files hashed (sha256) |
| Copy created under `/private/tmp` (real copy, `.DS_Store` ignored) | done |
| No file/dir in the copy is a symlink | 0 symlinks |
| No copy file resolves back into the original | 0 escapes |
| All mutating commands run only against the copy | yes |
| Original re-hashed and compared to the pre-run snapshot | **byte-identical (1213 files, before == after)** |
| Scratch alias map + raw output deleted | done |

The original corpus is not a git repository; integrity is proven by an
aggregate before/after sha256 comparison of all 1213 files. **The original was
not modified.**

## Corpus shape (aggregate)

The authorized corpus is a pre-curation capture vault: 145 registry documents
(≈mostly `interaction`, a few `correspondence`, some untyped), across 6
`(client, engagement)` groups, with **0 pre-existing dependency edges** and 117
flagged documents. The run used the largest same-client engagement (`C01/E01`,
69 documents). A different-client document (`D9101`) was available for the
cross-client refusal check; no same-client second engagement was present, so the
cross-engagement demonstration was covered by the automated suite rather than the
corpus (reported honestly below).

## Scenario executed (all 23 steps passed with expected exit codes)

Within one same-client engagement `C01/E01`:

- Created **2 managed analyses** (`A01` synthesis, `A02` hypothesis) and **1
  managed deliverable** (`A03` deck) via `analysis init` / `deliverable init`,
  wiring initialization relations (`A01` draws_from `D0001` + depends_on
  `D0002`; `A02` draws_from `D0001`,`D0003`; `A03` draws_from `A01`,`A02`) — 6
  operator-authored edges.
- Authored further edges via `folio links add` (source = a created, flagged
  document, so `--include-flagged` was required): `A01` draws_from `D0004`;
  `A02` depends_on `D0002`; `A03` draws_from `D0001` — plus the flagged-demo and
  restore edges. **≥ 8 canonical `operator_authored` edges** across both
  relations, using both initialization options and `links add`.
- **Idempotent add:** re-adding `A03 draws_from D0001` returned `changed: false`
  (exit 0), no fabricated provenance.
- **Remove → graph changes → restore:** removed `A01 draws_from D0004`
  (`changed: true`); `graph affected D0004 --include-flagged` returned **0**
  affected; after restoring the edge it returned **2** affected — proving graph
  results track the mutation.
- **Flagged-input opt-in:** `links add A01 draws_from A02` (both flagged) was
  **refused** without `--include-flagged` (exit 1, `flagged_input_requires_opt_in`)
  and **succeeded** with it (exit 0).
- **Cross-client refusal:** `links add A01 draws_from D9101` was **refused**
  (exit 1, `cross_client_forbidden`); the error disclosed only the
  operator-supplied target id and the source scope — no target metadata.
- **`graph explain A01`** (`--include-flagged`, JSON): `schema_version 1.1`, 4
  outgoing edges, **all 4 `operator_authored`**, each carrying an identity-only
  `authorship` block with keys `{authoring_source, relation, relationship_id,
  target_id}` (no timestamps, paths, or rationale), badges `[authored, flagged]`.
- **Directed `graph path A03 → D0001`** (`--include-flagged`): path found, a
  **2-hop** representative dependency path.
- **`graph affected D0001`** (upstream input): **3** affected with
  `--include-flagged` vs **0** by default — demonstrating default flagged
  exclusion vs explicit `--include-flagged`.
- **Human and JSON modes** both exercised.
- **Read-only proof:** the disposable library was sha256-hashed before and after
  running `explain`/`path`/`affected`; **hash unchanged** — the graph commands
  wrote nothing.

## Interpretation and limits

This run validates **workflow and command behavior** against a disposable copy
of real documents. It does **not** prove product demand, broad semantic accuracy
of the authored relations, or production readiness. Semantic edge selection was
an operator-reviewed reading of the disposable documents for the purpose of
exercising the commands. Demand for graph-traversal operations over this corpus
remains **NOT EVALUATED** (the vault has ~0 native dependency edges); that risk
is accepted per product-owner authorization.
