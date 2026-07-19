---
id: folio-relation-capture-operations-D.5-claude-sonnet-verifier
deliverable_id: folio-relation-capture-operations
phase: D.5
role: verifier
family: claude-sonnet
assigned_family: claude-sonnet
actual_family: claude-sonnet
provider_limited_fallback: false
canonical_p3_evidence: false
evidence_cap: direct-run
status: completed
evidence_labels_used: [direct-run, static-inspection]
---

# Verifier — folio-relation-capture-operations / D.5 (claude-sonnet)

Independent verification session on branch `agent/relation-capture-operations`
(worktree at `/Users/Jonathan_Oh/Developer/folio.love`, HEAD `feb6190` with
uncommitted D.4 fix diff present in the working tree — `docs/specs/folio_relation_capture_operations_spec.md`,
`folio/capture.py`, `folio/link_authoring.py`, `folio/managed_docs.py`,
`tests/test_capture.py`, `tests/test_link_authoring.py`,
`tests/test_managed_docs.py`, 7 files / +181/-14). This session is a fresh
Claude-family session distinct from the author and from the prior
`D.5-codex-verifier` fallback session; no findings or conclusions were
carried over uncritically — each check below was re-run directly.

## Commands run

1. `cd /Users/Jonathan_Oh/Developer/folio.love && .venv/bin/python -m pytest tests/ -q`
   → exit `0`. Output: `2618 passed, 5 skipped in 43.35s`.

2. `.venv/bin/python -m pytest tests/test_capture.py tests/test_link_authoring.py tests/test_managed_docs.py tests/test_deliverable_docs.py tests/test_analysis_docs.py tests/test_graph_queries.py tests/test_graph_queries_unit.py tests/test_packaging.py -q`
   → exit `0`. Output: `137 passed in 7.58s`.

3. Read `folio/link_authoring.py::recompute_graph_input_fingerprint` (lines
   248–289) directly. Confirmed `entry_from_dict(row)` is called inside a
   per-target loop (`for t in unique:`) wrapped in its own
   `try/except (TypeError, ValueError, KeyError): continue`, and a dangling
   row (`not isinstance(row, dict)`) is skipped before the call — so one
   malformed/dangling registry row can no longer abort the fingerprint
   recompute for the whole document. Then ran:
   `.venv/bin/python -m pytest tests/test_link_authoring.py::test_recompute_tolerates_malformed_registry_row tests/test_capture.py::test_add_malformed_remaining_row_does_not_crash_json tests/test_capture.py::test_atomic_write_text_cleans_tmp_on_failure tests/test_capture.py::test_double_fault_manual_recovery -v`
   → exit `0`. Output: `4 passed in 1.69s`, each test individually reported
   `PASSED`.

4. `grep -rn "def test_atomic_write_text_cleans_tmp_on_failure\|def test_double_fault_manual_recovery" tests/*.py`
   → both found in `tests/test_capture.py` (lines 403 and 416
   respectively); read bodies directly — the first monkeypatches
   `Path.replace` to raise and asserts the `.tmp` sibling is gone and the
   target was not created (no orphan tmp file survives a failed atomic
   write); the second forces `save_registry` and the rollback
   `_atomic_write_bytes` to both raise, then asserts `CaptureError` code
   `write_failed` with `extra["recovery"] == "manual_required"` (double-fault
   correctly downgrades from `rolled_back` to `manual_required` rather than
   masking the second failure). Both pass per check 3's run above.

5. `.venv/bin/python -m pytest tests/test_graph_queries.py -q -k gt`
   → exit `0`. Output: `14 passed, 14 deselected in 2.65s` — exactly the 14
   frozen GT scenarios, no more, no fewer.
   `git diff --stat HEAD -- tests/test_graph_queries_unit.py tests/test_graph_queries.py`
   → empty output (no diff): neither file is touched by the D.4 fix diff
   (`git log --oneline -3 -- tests/test_graph_queries_unit.py` shows its last
   change was in `e4c6933`, the original feature commit, not a D.4 fix
   commit). Read `test_three_origin_classes`
   (`tests/test_graph_queries_unit.py:141-165`) directly — it still asserts
   exactly the three non-operator origin classes (`proposal_promoted`,
   `digest_aggregation`, `legacy_or_unattributed`) plus confirmation-identity
   field set, unchanged. Ran it explicitly alongside the fourth-class
   precedence test:
   `.venv/bin/python -m pytest tests/test_graph_queries_unit.py::test_three_origin_classes tests/test_graph_queries_unit.py::test_four_way_origin_precedence -v`
   → exit `0`. Output: `2 passed in 0.23s`.

6. Optional CLI spot-check (convenient, performed). Built a throwaway
   library via the existing `tests/test_capture.py::build_library` fixture
   helper (real fixture, not hand-rolled) under the scratchpad directory,
   then drove the real installed CLI as a subprocess (not the pytest
   `CliRunner`):
   - `python -m folio -c <cfg> links add a_src ctx_noeng --relation depends_on --reason "spot-check verification" --json`
     → exit `0`. JSON envelope: `"ok": true`, `"result": {"origin":
     "operator_authored", "relation": "depends_on", "target_id":
     "ctx_noeng", "changed": true, ...}`.
   - Inspected `a_src.md` frontmatter afterward: `depends_on: [ctx_noeng]`
     canonical relation present, `_llm_metadata.links.authored_relationships`
     provenance entry present (`authoring_source: folio links add`,
     rationale recorded), and `_llm_metadata.graph.input_fingerprint`
     recomputed to a fresh `sha256:` value.
   - `python -m folio -c <cfg> links status ClientA/e1` (read-only) → exit
     `0`, table output correctly shows `a_src | 0 | 1` (0 pending, 1
     confirmed), reflecting the operator-authored edge with no pending
     proposal artifact created.
   - Scratchpad library removed after inspection (throwaway, outside the
     repo).

## Fix verification

- [x] D-1 BLOCKER fix: `entry_from_dict` in
  `recompute_graph_input_fingerprint` is guarded per-target (try/except
  inside the loop, dangling rows skipped before the call) — a single
  malformed registry row can no longer raise a raw `TypeError`/crash for
  the whole fingerprint recompute.
- [x] `test_recompute_tolerates_malformed_registry_row`
  (`tests/test_link_authoring.py:87`) exists and passes.
- [x] `test_add_malformed_remaining_row_does_not_crash_json`
  (`tests/test_capture.py:429`) exists and passes (CLI-level, asserts a
  clean JSON envelope with `ok: true`, no traceback, when a malformed row
  is already present in the source's canonical set during a valid new add).
- [x] `test_atomic_write_text_cleans_tmp_on_failure`
  (`tests/test_capture.py:403`) exists and passes — no orphan `.tmp` file
  survives a failed `Path.replace`.
- [x] `test_double_fault_manual_recovery` (`tests/test_capture.py:416`)
  exists and passes — a second (rollback) failure downgrades recovery
  status to `manual_required` rather than silently succeeding or crashing
  uncaught.
- [x] The 14 frozen GT scenarios (`tests/test_graph_queries.py -k gt`) still
  pass, exactly 14 selected, 14 deselected — no scenario count drift.
- [x] The three-origin-class test (`test_three_origin_classes`) is
  unchanged (no diff against HEAD, last touched by the original feature
  commit `e4c6933`, not any D.4 fix commit) and passes, alongside the
  fourth (operator_authored) precedence test.
- [x] Optional CLI spot-check on a throwaway library: read-only `links
  status` and an `operator_authored` `links add` both behave correctly
  end-to-end (JSON envelope, frontmatter provenance, fingerprint recompute,
  status table).

## Verdict

PASS
