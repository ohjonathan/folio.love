---
id: folio-relation-capture-operations-D.2-gemini-adversarial
deliverable_id: folio-relation-capture-operations
phase: D.2
role: adversarial
family: claude-sonnet
assigned_family: gemini
actual_family: claude-sonnet
provider_limited_fallback: true
provider_limited_substitute: true
strict_p3_gap: "external provider (Gemini/Google) blocked by route profile; ran claude-sonnet"
canonical_p3_evidence: false
status: completed
evidence_labels_used: [static-inspection, direct-run]
---
> ⚠️ Provider-limited fallback artifact (warning-only, non-canonical P3 evidence). Independent Claude-family session; external-provider diversity harness-blocked. Does NOT certify strict-P3. Draft PR remains subject to maintainer review.

# Adversarial review — folio-relation-capture-operations / D.2 / adversarial (assigned gemini)

## Method

Implementation-correctness attack against `agent/relation-capture-operations` (diff base `d66eb51`,
37 files, +5286/-153) versus the frozen spec
(`docs/specs/folio_relation_capture_operations_spec.md`). Read `folio/capture.py`,
`folio/managed_docs.py`, `folio/link_authoring.py`, `folio/envelope.py`, `folio/deliverable_docs.py`
in full, plus the diffs to `folio/graph_projection.py`, `folio/graph_queries.py`,
`folio/tracking/registry.py`, `folio/cli.py`, `folio/analysis_docs.py`, `folio/links.py`. Ran the full
credential-free suite (`.venv/bin/python -m pytest -q`: **2612 passed, 5 skipped**), the targeted
capture/managed-doc/envelope/graph suites individually (**137 passed**), and eight standalone
adversarial repro scripts against the live modules (direct API calls and, for the highest-severity
finding, an end-to-end CLI `--json` invocation via `CliRunner`) to test the eight attack angles in the
assignment brief. Every finding below is confirmed by an executed repro, not inference from reading
alone. I also independently re-derived (and did not find fault with) most of what the sibling
`D.2-claude-sonnet-peer` review already verified-correct (transaction discipline, byte-snapshot
rollback happy path, `_classify_origin`/`compute_previous_origin` agreement, redact-after-classify,
idempotency/no-fabrication, envelope/exit contract, graph read-path additivity) — this review focuses
on what that pass did not exercise.

## Attack findings

**[BLOCKER] A malformed-but-present registry entry for any target in a document's *current*
`depends_on`/`draws_from` union crashes `links add`/`links remove`/`analysis init`/`deliverable init`
with an unhandled `TypeError`, not a `CaptureError` — directly falsifying the spec's own "cannot crash"
guarantee.** Spec §7 (frozen): "The recompute is defensive: it folds in only registry-present targets,
so a repair-remove that leaves a dangling remaining target *cannot crash*." That claim is true only for
**absent** targets (`folio/link_authoring.py:271`, `if t in decks` correctly filters those out). It is
false for a target that **is** present in `registry_data["decks"]` but whose entry dict is missing a
`RegistryEntry`-required field (`title`, `markdown_path`, or `deck_dir` — none of which have dataclass
defaults). `load_registry`'s `_corrupt` gate only checks that the top-level `decks` key is a dict
(`folio/tracking/registry.py:106-129`); it never validates individual entries, so this form of
corruption sails past `registry_corrupt` undetected and is only discovered deep inside
`recompute_graph_input_fingerprint` → `entry_from_dict` → `RegistryEntry(**filtered)`.

Repro (`capture.add_relationship`, direct API): source `a_src` already has an *existing*,
already-linked `draws_from: ["ghost"]` edge (irrelevant to the edge being added) where
`decks["ghost"] = {"id": "ghost", "markdown_path": "..."}` (missing `title`/`deck_dir`). Adding an
unrelated, fully valid edge (`a_src --draws_from--> ev`) crashes:

```
File "folio/capture.py", line 357, in add_relationship
    la.recompute_graph_input_fingerprint(fm, registry_data)
File "folio/link_authoring.py", line 271, in recompute_graph_input_fingerprint
    entries = [entry_from_dict(decks[t]) for t in unique if t in decks]
File "folio/tracking/registry.py", line 368, in entry_from_dict
    return RegistryEntry(**filtered)
TypeError: RegistryEntry.__init__() missing 2 required positional arguments: 'title' and 'deck_dir'
```

Confirmed at the CLI layer too, via `folio links add a_src ev --relation draws_from --reason r --json`
(`CliRunner`): `exit_code == 1`, **`stdout == ""`** (no envelope at all — the crash happens before
`links_add_cmd` reaches its `except CaptureError` branch, which is the *only* exception handler in that
command), and the raw Python traceback is what a `--json`-driven automated caller actually receives.
This directly breaks §10.2's "under `--json`, a domain failure prints the envelope once to stdout and
exits 1" contract — worse than a documented domain failure, since there is nothing to parse at all. The
same call site (`la.recompute_graph_input_fingerprint`) is shared by `remove_relationship`
(`folio/capture.py:432`) and `create_managed_document` (`folio/managed_docs.py:254`, reached via any
`--draws-from`/`--depends-on` target at `analysis init`/`deliverable init`), so all four mutation
commands share this crash surface — not just the one exercising it directly, but any command mutating a
document that already carries *any* malformed-registry-entry target in its canonical relation lists,
even a target unrelated to the specific edge being added/removed. No file was corrupted in the repro
(the crash occurs before `_apply_write`/`_atomic_write_text`, confirmed byte-identical before/after), so
this is a robustness/contract defect, not a data-loss defect — but it is a real, fully reproducible gap
against a named frozen guarantee, in a document-graph feature whose whole point is degrading gracefully
against exactly this kind of pre-curation, heterogeneously-corrupted registry data. Fix: either (a) make
`entry_from_dict` tolerant of missing required fields (fall back to registry-fallback-safe defaults, or
skip the entry the way the `t in decks` filter already skips absent ones), or (b) wrap the
`recompute_graph_input_fingerprint` call sites in `capture.py`/`managed_docs.py` to convert any
`Exception` there into `CaptureError("registry_corrupt", ...)`, and add a regression test seeding one
malformed-but-present `decks` entry alongside an otherwise-valid mutation.

**[CONCERN] The frozen "byte-identical on any handled failure" invariant (§7) has a reproducible gap:
a handled failure during the *first* atomic write leaves an orphaned `.tmp` artifact with the full
attempted new content, contradicting both the spec text and the `CaptureError` message's own claim.**
`capture._apply_write` calls `enrich._atomic_write_text(source_md, new_content)` first; on `OSError` it
raises `CaptureError("write_failed", "...no changes applied.", extra={"recovery": "rolled_back"})` —
i.e., it asserts the library is untouched. But `_atomic_write_text`
(`folio/enrich.py:89-94`, a pre-existing helper this PR reuses unmodified for both `capture.py` and
`managed_docs.py`) does no cleanup on failure:

```python
def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")   # <- can raise after partially/fully writing
    tmp_path.replace(path)                            # <- can raise after tmp_path is fully written
```

Repro: monkeypatch `pathlib.Path.replace` to raise `OSError` specifically for the `a_src.md.tmp` rename
(simulating a disk-full/permission failure mid-rename, after the tmp file's content is already fully
written). `capture.add_relationship` raises the expected `write_failed`/`rolled_back` `CaptureError`,
but a directory listing before/after shows a new file left behind:
`ClientA/e1/analysis/synthesis/a_src.md.tmp` (containing the complete new frontmatter — including the
freshly-minted `operator_authored` receipt and the operator's `--reason` text — that was never supposed
to exist per the "no changes applied" message). Compare this to the **sibling** helper this same PR
relies on for the registry write, `tracking/registry.py::_atomic_write_json`
(pre-existing, lines 421-453), which explicitly guards this exact case: `"Clean up orphan temp file on
disk-full / read-only"` → `tmp_path.unlink(missing_ok=True)` in its `except OSError` branch. The two
atomic-write primitives this feature composes into one transaction have inconsistent failure-cleanup
guarantees, and the weaker one (document write) is the one whose failure message makes the stronger
("byte-identical"/"no changes applied") claim. Impact is bounded — the stray `.tmp` file is never
mistaken for a document by `rebuild_registry` (`rglob("*.md")` does not match `*.md.tmp`), so no
registry corruption follows — but it is a real, reproducible violation of a "frozen invariant" the spec
states without qualification, and in the double-fault ("manual recovery required") path this same
leftover artifact would sit alongside the state an operator is asked to manually reconcile, adding
noise exactly when they can least afford it. Fix: give `_atomic_write_text` (or a
capture-module-local wrapper around it) the same `except OSError: tmp_path.unlink(missing_ok=True)`
guard `_atomic_write_json` already has, and add a test asserting no `*.tmp` file survives a handled
document-write failure.

**[CONCERN] The pre-lock/post-lock write-gating re-validation is narrower than §7's own framing, and
the gap is independently demonstrable (though currently unreachable through any shipped command).**
§7 states the lock re-validation closes "the pre-lock TOCTOU window for Folio's own lock-taking
writers, which serialize on this single lock," and enumerates what gets re-checked under the lock: "id
integrity, idempotency..., and — for add — the scope gate and the flagged gate." `target_not_found`
(one of `add`'s pre-lock write-gating checks, §6.1 item 7) is conspicuously absent from that
re-validation list, and the code matches the spec's own omission
(`folio/capture.py:330-350`, the in-lock block never re-checks `target_id not in registry_data["decks"]`).
Repro: monkeypatch `capture._load_registry_or_raise` so its *first* (pre-lock) call succeeds normally,
then — as a side effect of that same call — removes the target (`"ev"`) from `registry.json` on disk,
simulating a concurrent deletion that lands in the window between the pre-lock check and lock
acquisition. The subsequent in-lock re-validation reaches `_classify_add_scope` with an empty
`target_meta` (`{}`, since the target is now genuinely absent from `decks`) and raises
**`target_unscoped`** — not `target_not_found` — because the scope gate's "unscoped, no client at all"
branch (`folio/capture.py:165-170`) fires first and is the only check that runs. This is a real taxonomy
divergence a `--json`-consuming script matching on `error.code` would observe. Currently *latent*: I
grepped the whole `folio/` tree and found `tracking/registry.py::remove_entry` has **zero** production
callers, so no shipped, lock-taking Folio command can currently delete a `decks` entry inside this race
window — the scenario requires either a future doc-deletion/archival feature wired to the same lock, or
direct `registry.json` tampering outside Folio's own writers (already a different, accepted threat
model per §6.1 rule 3's containment framing). Given that, I am not rating this a blocker, but the
spec's own "closes the pre-lock TOCTOU window" language is not fully accurate as written, in the same
spirit as the B.2-round finding about the residual-risk framing — this time demonstrated against the
*shipped* code, not the design doc. Fix: either add `target_id not in registry_data["decks"]` as an
explicit in-lock re-check for `add` (cheap, and correctly restores `target_not_found` semantics), or
narrow §7's claim to name exactly the four re-checked conditions without the broader "closes the
TOCTOU window" framing.

**[NIT] §8.3's tie-break prose for `removed_relationships` describes a different rule than what the
code implements, though both are deterministic.** Spec: "The list is kept sorted by `(removed_at,
relationship_id)`; ties (same timestamp) are broken deterministically by a stable sort preserving
append order." Repro: two removals of *different* edges issued with the identical `now_iso` timestamp
(`link_authoring.append_removed_record` called twice with `now_iso="2026-01-01T00:00:00Z"` but
different `target_id`s) do **not** preserve append/call order — they come back sorted by
`relationship_id` (a content hash), i.e. whichever edge happens to hash lower sorts first, independent
of which removal actually ran first. This is fully deterministic (the actual load-bearing property for
reproducible JSON), so it is not a functional bug, but the prose's "preserving append order" phrase only
holds when the **full** `(removed_at, relationship_id)` key ties (e.g. the same edge removed twice in
the same instant, which is genuinely append-order-stable via Python's stable sort) — not for the more
general "same timestamp, different edges" case the sentence appears to describe. Recommend clarifying
§8.3 to say ties are broken by `relationship_id` value, with append order only guaranteed as a
consequence of stability when `relationship_id` also matches. No code change needed.

## Verified-clean (attacked, not broken)

- **Privacy / redact-after-classify**: `_classify_add_scope`/`_classify_init_target` never leak target
  client/engagement/title on `cross_client_forbidden`; `graph_projection._authorship_index` exposes only
  the four identity fields (never `authored_at`/`rationale`); cross-client **source** nodes never have
  their frontmatter read at all in `build_projection`, so no operator-authorship edge is ever derived
  from a redacted node. No absolute paths found in any error message path I traced.
- **Symlinked library root**: a `library_root` reached *through* a symlink (config points at a symlink
  to the real library) is **not** falsely rejected by `resolve_within_root` — confirmed with a live
  repro (`add_relationship` under a symlinked root succeeds normally). A crafted `client=".."` for
  `deliverable init`'s path resolver is neutralized twice over: `sanitize_token` strips `/` (so
  multi-segment traversal collapses to one literal, harmless component), and even the single-segment
  `".."` case is caught cleanly by the existing `resolve_within_root` → `path_escape` gate before any
  write.
- **Idempotency / no relabeling**: re-`add`-ing a legacy or `proposal_promoted` edge is a lock-free
  no-op that reports the *true* prior origin (via `compute_previous_origin`), never `operator_authored`;
  a no-op `remove` appends nothing; removing one relation to a target never strips a *different*
  relation's receipt to the same target (confirmed both by the existing unit test and independently).
- **Append-only receipts across cycles**: add→remove→add→remove on the same edge yields exactly two
  `removed_relationships` entries (both retained, never overwritten) with the *same* deterministically
  re-derived `relationship_id` each time, correctly ordered by `removed_at`.
- **Scalar-legacy coercion**: a bare-scalar `draws_from: "id"` is never character-split by
  `_add_canonical_relationship`, `_remove_canonical_relationship`, or `_current_input_ids` — confirmed
  directly against all three call sites, not just the one with an existing unit test.
- **Lock discipline**: validation-only failures that occur *inside* the lock (e.g. a scope-gate failure
  discovered only after re-validation) release the lock correctly (confirmed by acquiring it manually
  immediately after the failure); no-op paths never touch the lock file at all.
- Full regression suite green (`2612 passed, 5 skipped`), including the graph-query/Tier-4-adjacent
  suites, with no origin-classification regression for pre-existing (no-`authored_relationships`)
  fixtures.

## Disposition

BLOCK — one reproducible crash (unhandled `TypeError` instead of a domain error, confirmed to also
empty-out the `--json` contract at the CLI layer) against an explicit "cannot crash" spec guarantee is
sufficient on its own to withhold approval; the two CONCERNs (byte-identical gap on a handled write
failure, and the narrower-than-claimed lock re-validation) should be fixed or the spec's frozen language
corrected before this is treated as fully meeting §7's own invariants. Non-blocking findings elsewhere
(privacy, symlink/path-escape, idempotency, append-only receipts, scalar coercion, lock discipline) held
up under direct adversarial repro and need no further action.
