---
title: Folio Relation-Capture Operations Specification
id: folio_relation_capture_operations_spec
type: spec
status: draft-for-review
version: "1.0"
authority: aligned
depends_on:
  - folio_ontology_architecture
  - v1_7_0_folio_document_graph_operations_spec
created: 2026-07-19
modified: 2026-07-19
---

# Folio Relation-Capture Operations Specification

**Deliverable:** `folio-relation-capture-operations`
**Status:** draft-for-review (Phase A)
**Authorization:** product-owner authorized; demand uncertainty accepted as documented risk (Issue #92 closed as superseded). No new demand gate.

## 1. Overview

This slice makes Folio's canonical dependency relations `depends_on` and
`draws_from` practical to author and inspect in normal operator workflows. It
adds:

1. Direct operator authoring commands `folio links add` / `folio links remove`.
2. A managed `folio deliverable init` creation command.
3. Hardening + `--json` for `folio analysis init`.
4. Truthful operator-authorship provenance receipts.
5. A new `operator_authored` graph edge-origin class exposed through
   `graph explain` / `graph path` / `graph affected`, under a documented
   graph-JSON `schema_version` 1.0 → 1.1 extension.

`depends_on` and `draws_from` remain **operator-authored**. This slice adds **no**
automatic LLM inference of these relations. `folio enrich` continues to propose
only `supersedes` and `impacts`; `folio digest` continues to auto-write its
aggregation `draws_from` edges (unchanged).

## 2. Non-goals (frozen)

Not implemented here: automatic LLM proposal of `depends_on`/`draws_from`; a
persistent graph database; a graph cache/sidecar/index; MCP graph mutation;
automatic relation backfill in any corpus; cross-client traversal or authoring;
fuzzy-title mutation; corpus publication; interviews or demand gates; a package
version bump; a git tag; a GitHub Release; PyPI publication; changes to the
release workflow; unrelated refactors. The released `v1.7.0` tag and artifacts
are not altered, and the historical v1.7.0 spec is not rewritten to imply it
shipped the fourth origin class.

## 3. CLI grammar and examples

### 3.1 `folio links add` / `folio links remove`

```
folio links add SOURCE_ID TARGET_ID \
  --relation depends_on|draws_from \
  --reason TEXT \
  [--cross-engagement] \
  [--include-flagged] \
  [--json]

folio links remove SOURCE_ID TARGET_ID \
  --relation depends_on|draws_from \
  --reason TEXT \
  [--json]
```

The `folio links` group help is updated to cover **both** direct relationship
authoring (`add`/`remove`) and proposal review (`review`/`status`/`confirm`/
`reject`/`confirm-doc`/`reject-doc`). The `add`/`remove` help docstrings state
that `SOURCE_ID`/`TARGET_ID` are **exact registered document ids** (no title
matching, unlike `graph explain/path/affected`) and explain the stored direction
`SOURCE --RELATION--> TARGET`.

Examples:

```
# An analysis depends_on engagement context:
folio links add clienta_e1_analysis_20260719_market-sizing clienta_e1_context_ddq \
  --relation depends_on --reason "sizing is scoped to the DDQ context"

# A deliverable draws_from an analysis:
folio links add clienta_e1_deliverable_20260719_final-deck \
  clienta_e1_analysis_20260719_market-sizing \
  --relation draws_from --reason "deck's sizing page is built from this analysis"

# Remove a mistaken edge (repair-capable, idempotent):
folio links remove clienta_e1_deliverable_20260719_final-deck \
  clienta_e1_analysis_20260719_market-sizing \
  --relation draws_from --reason "page removed from deck"
```

### 3.2 `folio deliverable init`

```
folio deliverable init SUBTYPE \
  --title TEXT --client TEXT --engagement TEXT \
  [--authority captured|analyzed|aligned|decided] \
  [--draws-from ID]... \
  [--depends-on ID]... \
  [--target PATH] \
  [--json]
```

`SUBTYPE ∈ {deck, memo, model, recommendation}`.

### 3.3 `folio analysis init` (hardened; CLI-compatible)

```
folio analysis init SUBTYPE \
  --title TEXT --client TEXT --engagement TEXT \
  [--draws-from ID]... [--depends-on ID]... [--target PATH] [--json]
```

Existing subtypes, options, and default `authority: analyzed` are preserved. New:
`--json`, library locking, atomic rollback-safe writes, operator-authorship
receipts, clearer help, and symlink-safe containment.

## 4. Relationship direction (frozen)

The stored edge is always:

```
SOURCE_ID --RELATION--> TARGET_ID
```

Direction is never silently reversed or inferred. Canonical usage: an analysis
`depends_on` engagement context; an analysis `draws_from` evidence; a deliverable
`draws_from` analyses or evidence.

## 5. Identifier safety (frozen)

Mutation commands accept **exact registered source IDs and literal target IDs
only**. No fuzzy title resolution is used for writes. `depends_on` and
`draws_from` remain list-valued canonical fields; singular relations are not
accepted by these commands.

## 6. Validation rules

`--reason` is required and must be non-empty after `strip()`. An empty reason is
a Click parameter error (exit 2), not a domain error.

### 6.1 `add` (first matching failure wins)

1. `registry_corrupt` — `registry.json` missing or corrupt (never auto-rebuilt).
2. `source_not_found` — `SOURCE_ID` absent from the registry.
3. `path_escape` — the source's registry path does not resolve inside the
   library root (symlink-safe realpath containment).
4. `frontmatter_corrupt` — source frontmatter unreadable, or its `id` disagrees
   with the registry id.
5. `source_type_invalid` — source `type` is not `analysis` or `deliverable`.
6. `self_link` — `SOURCE_ID == TARGET_ID`.
7. `target_not_found` — `TARGET_ID` absent from the registry.
8. **Idempotency short-circuit** — if the exact `(relation, TARGET_ID)` edge is
   already present in the source's canonical list, the command is a successful
   no-op (`changed: false`); **no lock, no write, no receipt, no scope/flagged
   gate**. It must not rewrite or fabricate provenance and must not relabel a
   legacy or promoted edge as operator-authored.
9. Scope gate (only for a genuinely new edge; first matching condition wins):
   - A globally scoped `reference` target (no client, no engagement,
     `type: reference`) is allowed.
   - A target with **no client scope at all** and not a global reference →
     `target_unscoped` (it cannot be placed safely; evaluated before the
     cross-client comparison so a `None` client is never miscategorized).
   - `target.client != source.client` → `cross_client_forbidden` (always
     refused; the error message discloses only the operator-supplied `TARGET_ID`
     and the source scope — never the target's client, engagement, or title).
   - Same client, target has no engagement: a `type: context` target is allowed;
     any other unscoped target → `target_unscoped`.
   - Same client, same engagement → allowed.
   - Same client, different engagement → `cross_engagement_requires_opt_in`
     unless `--cross-engagement` is given.
10. Flagged gate (evaluated **after** the scope gate, so a refused cross-client
    target's frontmatter is never read): if either endpoint is flagged
    (`review_status == "flagged"`) and `--include-flagged` is not given →
    `flagged_input_requires_opt_in`.
11. Mutate. Resulting `origin` is `operator_authored`.

### 6.2 `remove` (repair-capable)

`remove` deliberately **skips** the `source_type_invalid`, `self_link`,
`target_not_found`, scope, and flagged gates so it can repair a dangling,
cross-client, cross-engagement, or otherwise-invalid existing edge. It still
enforces:

1. `registry_corrupt`.
2. `source_not_found`.
3. `path_escape` (source containment only; the target may be dangling/missing).
4. `frontmatter_corrupt`.
5. **Idempotency** — if the exact `(relation, TARGET_ID)` edge is not present,
   the command is a successful no-op (`changed: false`); it appends **no**
   removal receipt.
6. Mutate: remove only the exact stored `(relation, TARGET_ID)`; remove matching
   active authorship and proposal-confirmation metadata; append a removal
   receipt; preserve all unrelated relation values and metadata. Removal of a
   dangling target **succeeds** (never `target_not_found`).

## 7. Mutation behavior, transaction & concurrency guarantees

**Lock discipline (no-op is lock-free; every write-gating decision is under the
lock).** The command first performs read-only pre-checks *without* the lock:
`registry_corrupt`, `source_not_found`, `path_escape` (source), `frontmatter_corrupt`,
and (for `add`) `source_type_invalid`, `self_link`, `target_not_found`, plus the
idempotency check. If the result is an idempotent **no-op**, the command returns
`changed: false` (exit 0) **without acquiring the lock and without writing**. If
a real change is required, the library lock (`folio.lock.library_lock`) is
acquired (`lock_unavailable` if held), and then the source frontmatter is
re-read and **all write-gating decisions are re-evaluated under the lock**: `id`
integrity, idempotency (a concurrent add that already created the edge collapses
to a no-op), and — for `add` — the scope gate and the flagged gate. Only then is
the mutation applied and written. This closes the pre-lock TOCTOU window for
Folio's own lock-taking writers, which serialize on this single lock. (One
pre-existing repo path — `folio/converter.py`'s diagram-retry recompute — writes
frontmatter + `registry.json` without taking this lock; fixing that unlocked
writer is out of scope here and noted as a known limitation.)

> **Resolution (2026-07-19).** The limitation recorded above is now closed.
> `folio/converter.py`'s diagram-retry refresh holds this same
> `folio.lock.library_lock` across **both** per-slide sidecar emission and the
> deck-frontmatter + `registry.json` write — the lock is acquired *before* any
> sidecar is written, so contention leaves the **sidecars, deck frontmatter, and
> registry** unchanged. The deck and registry are re-read *inside* the lock
> (never from a pre-lock snapshot, so a concurrently authored, unrelated
> frontmatter change is preserved); writes go through operation-owned unique temp
> files (a pre-existing temp file is never overwritten or removed, and the deck's
> file mode is preserved); and the deck is rolled back to its exact prior bytes
> if the registry write fails. The Markdown body is preserved byte-for-byte,
> including CRLF line endings. Lock contention surfaces as an operator-visible
> `folio convert` failure — leaving the sidecars, deck frontmatter, and registry
> unchanged — with no traceback. The expensive extraction/render/provider portion
> of conversion deliberately stays outside the lock (image extraction and the
> diagram cache may already have been written; they are not part of the
> contention guarantee). The historical fact that PR #97 shipped this as an
> out-of-scope limitation is preserved above.

For an actual change (`changed: true`):

- Canonical relation lists are written through the shared, single-source
  helpers in `folio/links.py` and are sorted + deduplicated deterministically
  (`sorted(dict.fromkeys(values), key=str.lower)`). Legacy scalar values of a
  list-valued field are coerced with the same `str → [str]` rule the canonical
  helpers use (a scalar is never character-split).
- The Markdown body is preserved **byte-for-byte** (only the frontmatter block
  is re-serialized).
- Unrelated frontmatter keys are preserved semantically.
- The source document's `modified` field and the matching registry entry's
  `modified` are updated to the same date value.
- `_llm_metadata.graph.input_fingerprint` is recomputed from the union of the
  document's **current** `depends_on` + `draws_from` targets (read with the same
  scalar-safe coercion). The recompute is **defensive**: it folds in only
  registry-present targets, so a repair-remove that leaves a dangling remaining
  target cannot crash. `input_fingerprint` is removed (and an emptied `graph`
  sub-map pruned) only when the union of current canonical targets is empty — a
  dangling-but-listed target keeps the field present (staleness is then surfaced
  by `graph doctor`, which is the desired signal).

**Scope classification (frontmatter-authoritative, redact-after-classify).**
Consistent with the established codebase precedent (`graph_projection.build_projection`,
`links._resolve_target_flagged`), an endpoint's `client` / `engagement` / `type`
/ `review_status` for the scope and flagged gates are read from **frontmatter**
(authoritative; the registry index can drift between syncs), evaluated under the
lock. Reading a target's frontmatter to *classify* it does not leak it: the
cross-client refusal follows the projection's **redact-after-classify** pattern —
the error message and `result` echo only the operator-supplied `TARGET_ID` and
the source's own scope, never any field read from the target's frontmatter
(client, engagement, title). This makes cross-client refusal a real,
non-bypassable boundary rather than one defeated by ordinary registry staleness.

**Atomicity / rollback (frozen invariant):** on any **handled** failure a
mutation leaves the library **byte-identical** to its pre-command state. The
transaction: snapshot the original document bytes and the original
`registry.json` bytes; write the document atomically (temp-file + rename) first;
write the registry (also atomically) second. If the registry write fails after
the document write succeeded, restore the document from its raw byte snapshot
(atomically). Two failure outcomes are surfaced distinctly, even though both use
the `write_failed` code:

- **Rolled back cleanly** — document restore succeeded → message states the
  change was rolled back and the library is consistent; under `--json`,
  `error` carries `recovery: "rolled_back"`.
- **Manual recovery required** — the document restore itself also failed (e.g.
  disk exhaustion) → message explicitly says the library may be inconsistent and
  names the affected document id (library-relative); under `--json`, `error`
  carries `recovery: "manual_required"`. The guarantee does **not** claim
  byte-identical in this rare double-fault case.

The byte-identical invariant covers handled exceptions. It does not cover a hard
process kill / power loss between the two atomic writes. In that case the
authoritative canonical relation state remains consistent in the document
frontmatter (written first, atomically); the registry `modified` value is a
non-authoritative cache and may be left stale. It is **not** claimed that
`folio refresh` heals this (`reconcile_from_frontmatter` does not reconcile
`modified`); the staleness is benign and self-corrects the next time that
document is mutated (both files are rewritten together). No canonical state is
ever lost or partially written.

**Concurrency:** all mutation is serialized by the single library lock. Reads
(graph commands) take no lock and remain read-only.

## 8. Provenance receipt schemas (frozen)

All receipts live under the reserved `_llm_metadata.links` namespace, alongside
the existing `confirmed_relationships`. No operator names, machine usernames, or
other personal identity are ever stored.

### 8.1 `relationship_id`

```
relationship_id = "sha256:" + hex(sha256(
    json.dumps([source_id, relation, target_id, authoring_source],
               ensure_ascii=False, separators=(",", ":")).encode("utf-8")))
```

Stable and derived from `(source_id, relation, target_id, authoring_source)`.

### 8.2 `authored_relationships` (deterministically ordered by `relationship_id`)

```yaml
_llm_metadata:
  links:
    authored_relationships:
      - relationship_id: sha256:...
        relation: draws_from
        target_id: <target_id>
        authoring_source: folio links add      # or "folio analysis init" / "folio deliverable init"
        rationale: <--reason or neutral init rationale>
        authored_at: <ISO-8601 UTC>
```

- An idempotent add of an existing edge adds **no** record (no relabeling).
- `folio analysis init` and `folio deliverable init` create equivalent records
  for relations supplied at initialization, using truthful command-specific
  `authoring_source` values and a neutral initialization rationale.
- Existing canonical edges without a record remain legacy/unattributed.

### 8.3 `removed_relationships` (append-only; ordered by `(removed_at, relationship_id)`)

```yaml
_llm_metadata:
  links:
    removed_relationships:
      - relationship_id: sha256:...
        relation: draws_from
        target_id: <target_id>
        removal_source: folio links remove
        rationale: <--reason>
        removed_at: <ISO-8601 UTC>
        previous_origin: operator_authored     # operator_authored|proposal_promoted|digest_aggregation|legacy_or_unattributed
```

The removal-receipt `relationship_id` is resolved deterministically: if a
matching `authored_relationships` record exists, its `relationship_id` is
reused; otherwise it is minted via §8.1 using `authoring_source = removal_source`
(`"folio links remove"`). Receipt cleanup on removal is scoped by the exact
`(relation, target_id)` pair — never by `target_id` alone — so removing one
relation to a target never strips an unrelated relation's receipt to the same
target. The list is kept sorted by the composite key
`(removed_at, relationship_id)`; a `removed_at` tie is broken deterministically
by `relationship_id` (a stable content hash), so the ordering is reproducible
regardless of append order.

A no-op removal appends **no** record.

## 9. Graph-origin extension (frozen)

### 9.1 Fourth origin class

The observable edge-origin classes become four:

- `operator_authored`
- `proposal_promoted`
- `digest_aggregation`
- `legacy_or_unattributed`

### 9.2 Classification precedence

1. Matching direct-authorship receipt → `operator_authored`.
2. Else an automatically generated digest `draws_from` edge (source
   `subtype == "digest"`) → `digest_aggregation`.
3. Else matching proposal-confirmation receipt → `proposal_promoted`.
4. Else → `legacy_or_unattributed`.

Authorship **outranks** digest aggregation: a relation explicitly supplied to
`analysis init` (including a digest subtype) remains truthfully
`operator_authored`, while edges automatically written by `folio digest` (no
authorship receipt) remain `digest_aggregation`.

### 9.3 Exposure

`graph explain`, `graph path`, and `graph affected` expose stable authorship
identity on operator-authored edges via an `authorship` object containing
**identity fields only**: `relationship_id`, `relation`, `target_id`,
`authoring_source`. Volatile / sensitive fields (`authored_at`, `rationale`,
absolute paths, personal identity, nondeterministic values) are never exposed in
graph JSON. Operator-authored dependency edges are traversal-eligible by default
(they are not added to any exclusion path). Graph commands remain strictly
read-only.

### 9.4 Schema version

Because the released v1.7 specification declares exactly three origin classes,
this is a **documented graph-contract extension**:

- Graph JSON `schema_version` advances `1.0` → `1.1`.
- All other graph-envelope behavior (key order, determinism, redaction,
  exclusions) is unchanged and byte-compatible; the only additive changes are the
  new origin-class value and the identity-only `authorship` edge field.
- The node `source_fingerprint` computation (`graph_projection._fingerprint`) is
  **unchanged**: authorship-receipt identity is **not** folded into it.
  Authoring an edge already changes the node's canonical relation set, which is
  already folded into the fingerprint, so no separate provenance fold-in is
  needed and pre-existing `source_fingerprint` values for untouched nodes are
  preserved.
- The historical v1.7.0 spec is **not** rewritten. This spec documents the
  extension; `CHANGELOG.md`, `README.md`, and command docs are updated.
- `docs/architecture/Folio_Ontology_Architecture.md` receives one bounded,
  additive subsection defining the four edge-origin classes and the
  `authored_relationships` / `removed_relationships` provenance metadata. No
  existing ontology content is rewritten.

## 10. JSON contracts, error taxonomy, and exit codes

### 10.1 Envelope (mutation & init commands)

Deterministic JSON, fixed key order:

```json
{ "schema_version": "1.0", "command": "...", "ok": true|false,
  "result": { ... } | null, "error": { "code": "...", "message": "..." } | null }
```

`command ∈ {"links.add", "links.remove", "analysis.init", "deliverable.init"}`.
This envelope is **distinct** from the graph-query envelope (§9.4); its
`schema_version` is `"1.0"` (a new contract) and is independent of the graph
schema bump.

`result` includes at least: the source or created document id; the relation and
target (for link commands); `changed`; the resulting origin (or
`previous_origin` for `remove`) where applicable; a scope disclosure; and the output path as a
**library-relative** path. For the link commands (`links.add` / `links.remove`)
`result.scope` is the per-edge scope classification, one of `in_engagement`,
`cross_engagement`, `same_client_context`, `global_reference` (or `null` on a
`remove`, which is repair-capable and does not scope-gate). For the init
commands (`analysis.init` / `deliverable.init`), which create a document with
possibly several targets rather than one edge, `result.scope` is instead the
created document's own scope, formatted `<client>/<engagement>`. Absolute paths are never emitted —
neither in `result` **nor** in `error.message` (containment / write errors name
only library-relative paths or ids).

Human-mode output distinguishes a real change from a no-op: `changed: true`
prints an affirmative line (e.g. `✓ Added draws_from ...` / `✓ Removed ...`),
while `changed: false` prints a neutral no-op line (e.g. `• No change: edge
already present` / `• No change: edge not present`).

### 10.2 Exit codes

- `0` — success, including an idempotent no-op.
- `1` — domain, registry, frontmatter, scope, locking, or write-integrity
  failure.
- `2` — Click syntax / type validation failure (bad `--relation`, empty
  `--reason`, unknown option).

Under `--json`, a domain failure prints the envelope **once to stdout** and
exits `1`, with no duplicate human prose on stderr. Click (exit-2) errors remain
Click's own stderr usage messages and are not wrapped in the envelope.

### 10.3 Stable error codes

`registry_corrupt`, `source_not_found`, `target_not_found`, `source_type_invalid`,
`self_link`, `cross_client_forbidden`, `cross_engagement_requires_opt_in`,
`flagged_input_requires_opt_in`, `frontmatter_corrupt`, `path_escape`,
`lock_unavailable`, `write_failed` (plus `target_unscoped` for same-client
no-engagement non-context / non-global-reference targets, and `document_exists`
for an `init` command refusing to overwrite an existing document/registry id).
Removal of a dangling target succeeds and never returns `target_not_found`.

Fixable-gate messages name the enabling flag: `cross_engagement_requires_opt_in`
names `--cross-engagement`; `flagged_input_requires_opt_in` names
`--include-flagged`. `source_not_found` / `target_not_found` messages state that
these commands accept **exact registered ids only** (no title matching), to
avoid the trap that `graph explain/path/affected` resolve titles fuzzily while
write commands do not.

## 11. Managed document creation

`deliverable init` and the hardened `analysis init` share one creation core
(`folio/managed_docs.py`) that: takes the library lock for the whole
transaction (including any registry-corrupt recovery); validates every supplied
relation target ID against the registry **and applies the scope gate** before
any write; enforces symlink-safe containment on the output path; refuses to
overwrite an existing document file or registry id; assembles frontmatter
(common keys + canonical `depends_on`/`draws_from` lists + graph input
fingerprint + `authored_relationships` receipts); renders a subtype scaffold;
writes the document atomically then upserts the registry, unlinking the created
document on any post-write failure (rollback-safe).

**Init scope gate (frozen).** The document being created is the edge source; its
scope is the operator-supplied `--client` / `--engagement` (authoritative). Each
`--draws-from` / `--depends-on` target is classified against that scope
(frontmatter-authoritative, redact-after-classify, as in §7), first matching
condition winning:

- Cross-client target → **`cross_client_forbidden`**, always refused (no target
  metadata disclosed). This upholds §12 and the "no cross-client authoring"
  non-goal — closing the gap that init previously validated existence only.
- Same-client, different-engagement target → **`cross_engagement_requires_opt_in`**;
  `init` has no opt-in flag, so the message directs the operator to create the
  document and then author that edge with `folio links add --cross-engagement`.
- Same-client no-engagement `context` target → allowed.
- Globally scoped `reference` target → allowed.
- Same-engagement target → allowed.
- Any other unscoped target → **`target_unscoped`**.
- Unknown target id → **`target_not_found`**.

`init` does **not** apply a flagged gate: the newly created managed document is
itself `review_status: flagged` by design, and flagged targets are common in a
pre-curation library, so linking to them at creation is allowed.

**Registry-corrupt policy (per command, frozen).** The `init` commands preserve
`analysis init`'s existing recovery: a corrupt registry is rebuilt from
frontmatter and saved, now performed **inside the library lock**. The `links
add` / `links remove` mutation commands instead **refuse** on a corrupt registry
(`registry_corrupt`) and never rebuild — targeted edge mutation must not silently
mask corruption, whereas creation can safely re-derive the index.

`deliverable init`: creates a source-less `type: deliverable` document at
`library_root/<client>/<engagement>/deliverable/<subtype>/<id>.md` with
`status: active`, `curation_level: L1`, `review_status: flagged`,
`review_flags: ["deliverable_requires_review"]`, and default `authority:
captured` (a higher authority requires an explicit `--authority`). Subtype
scaffolds (deck/memo/model/recommendation) open with a clear "DRAFT — not
reviewed/approved/complete" banner and TBD sections. The document is registered
as `type: deliverable`. Source-less deliverables are recognized by
`rebuild_registry` and skipped by `folio refresh` (parallel to analyses).

`analysis init`: unchanged CLI surface and `authority: analyzed` default;
gains the shared lock/atomic/receipt/containment behavior, `--json`, and clearer
help. `folio digest` provenance is unchanged.

**Flagged-workflow note.** Because a freshly created managed document is
`review_status: flagged`, a subsequent `folio links add` **from** that document
(source-flagged) requires `--include-flagged`. Both `init` commands surface this
with frozen note text — human output includes a line matching
`Note: this document is review_status: flagged; author edges from it with `folio
links add ... --include-flagged``, and `--json` includes `result.review_status:
"flagged"` and `result.flagged_note` carrying that same guidance. The README
workflow narrative states it too, so the happy path is not a surprise. Clearing
the flag is done through existing curation (`folio promote` / frontmatter
review), not by these commands.

## 12. Security & scope boundaries (frozen)

- Registry paths must resolve inside the configured library root without symlink
  escape (realpath containment); a violation is `path_escape`.
- Cross-client additions are always refused, and cross-client refusal discloses
  no target metadata.
- No credentials, no personal identity, and no corpus content are written to any
  committed artifact.
- Graph commands are read-only; no persisted graph/cache/index/sidecar is
  created.

## 13. Compatibility & migration

- `analysis init`'s existing CLI contract is preserved; existing tests and
  human output remain valid; `--json` is additive.
- Existing canonical edges without authorship receipts remain
  `legacy_or_unattributed`; there is **no** backfill.
- Legacy scalar values of a list-valued canonical field are normalized to a list
  when that field is mutated (a required representational change; the Markdown
  body is untouched).
- Graph JSON consumers must accept `schema_version: "1.1"` and the additive
  `operator_authored` origin class + identity-only `authorship` edge field.
- `analysis init` edges shift from `legacy_or_unattributed` to
  `operator_authored`; this is the intended behavior change and is noted in the
  CHANGELOG.

## 14. Acceptance criteria

### 14.1 Automated tests

Unit, CLI, integration, and regression coverage for at least: add
`depends_on`/`draws_from`; remove each; add/remove idempotency; required reasons;
exact-ID handling; unsupported relation; invalid source type; missing
source/target; self-link refusal; cross-client refusal without leaking target
metadata; same-client cross-engagement refusal + opt-in; flagged refusal +
opt-in; same-client context target without engagement; global reference target;
invalid unscoped target; repair removal of dangling and cross-scope edges;
canonical sorting/dedup; authorship receipt creation + ordering; no provenance
fabrication on an existing edge; removal-receipt behavior; cleanup of matching
active provenance; fingerprint recompute + removal; registry `modified` sync;
body preservation; lock contention; atomic rollback on document or registry
failure; malformed/missing registry taxonomy; malformed frontmatter; target path
escape and symlink escape; deterministic JSON; no duplicate stderr in JSON mode;
deliverable subtype/metadata/path/registry creation + collision refusal;
analysis-init backward compatibility; `operator_authored` classification; origin
precedence (incl. digest-subtype-with-receipt → `operator_authored` and
digest-auto → `digest_aggregation`); graph schema 1.1; `explain`/`path`/
`affected` observing added edges; graph results changing after removal; graph
commands remaining read-only; and all frozen v1.7 Tier-4 graph scenarios
continuing to pass. Focused suites run first, then the full credential-free
suite.

Additional named scenarios required by the B.1 design review (blockers/concerns
closed in B.3): init refuses a cross-client target (both `analysis init` and
`deliverable init`) without leaking target metadata; init refuses a same-client
cross-engagement target and directs to `links add --cross-engagement`; the
`links add`/`links remove` registry-corrupt refusal vs. the `init` rebuild-on-
corrupt recovery (each asserted); removal receipt cleanup is scoped by
`(relation, target_id)` and does not strip a co-target edge under a different
relation; a removal receipt on a legacy edge (no prior authored record) mints a
deterministic `relationship_id`; `error.message` never contains an absolute
path; opt-in error messages name their enabling flag; human-mode no-op wording
differs from a real change; and a regression guard asserts the frozen gold
corpus notes carry no `authored_relationships` (protecting the "classification
unchanged" claim). The `write_failed` double-fault path surfaces a distinct
"manual recovery required" message (`error.recovery == "manual_required"`).

B.2 additions: the read-path origin (`_classify_origin` via `graph explain`) and
the write-path `previous_origin` recorded by `links remove` agree for the same
edge across all four classes; the `init` flagged-note text appears in both human
and `--json` output; and scope classification uses frontmatter (not the registry
index) so a target whose registry client is stale relative to its frontmatter is
still classified correctly (cross-client still refused).

### 14.2 Disposable real-corpus field validation

The workflow is exercised against a disposable copy of the authorized corpus
under the safety protocol (pre-run integrity snapshot; copy into `/private/tmp`;
symlink-escape proof; mutations only on the copy; post-run byte-identical proof
of the original; deletion of scratch alias maps). The scenario authors ≥ 8
canonical edges across both relations in one same-client engagement, exercises
idempotency, removal + restore, flagged opt-in, `graph explain/path/affected`,
default flagged exclusion vs `--include-flagged`, and both human + JSON modes.
Four sanitized artifacts (report, session log, chat log, prompt) are produced
using aliases only (`D####`, `A##`, `E##`, `C##`). Results are reported as
workflow/behavioral validation only — not proof of demand, semantic accuracy, or
production readiness.
