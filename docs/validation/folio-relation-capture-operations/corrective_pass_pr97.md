---
id: folio-relation-capture-operations_corrective_pass_pr97
deliverable_id: folio-relation-capture-operations
phase: D.4b
role: fix-author
family: claude-opus
status: completed
supersedes_claim: "the original D.6 'COMPLETE / all gates pass / redaction clean' verdict"
---

# Blocking corrective pass — PR #97

A blocking review reproduced five defects that made the original "COMPLETE / all
gates pass / redaction clean" verdict unsupportable. All five are fixed on the
existing branch `agent/relation-capture-operations` with normal corrective
commits (no rewrite / force / hook-bypass / merge / release / corpus access).
This document records root cause + fix + regression coverage for each.

## 1. Missing-registry behavior

**Root cause:** `registry.load_registry()` represents a *missing* `registry.json`
as a valid empty registry (no `_corrupt` flag), so `capture._load_registry_or_raise`
passed it through and `links add/remove` then returned `source_not_found` —
contradicting the frozen `registry_corrupt` taxonomy. Managed init, on a missing
registry, created a new registry containing only the new document (pre-existing
documents dropped).

**Fix:**
- `folio/capture.py::_load_registry_or_raise` now fails closed: a missing
  `registry.json` raises `registry_corrupt` (as does a `_corrupt` load).
- `folio/managed_docs.py::create_managed_document` detects a missing **or**
  corrupt registry and rebuilds it from frontmatter **in memory** under the
  library lock (see §3), so a populated library with a missing registry retains
  every rebuild-discovered entry plus the new one.

**Regression:** `test_capture.test_add_missing_registry_is_registry_corrupt`,
`test_remove_missing_registry_is_registry_corrupt`,
`test_managed_docs.test_init_missing_registry_populated_rebuilds_all_plus_new`,
`test_init_missing_registry_empty_succeeds`.

## 2. Target containment fail-closed

**Root cause:** both `_target_meta` helpers caught a containment failure and fell
back to the registry row, so a target whose `markdown_path` is a symlink escaping
the library root could be classified as same-client from stale registry metadata.

**Fix:** `folio/capture.py::_target_meta` and `folio/managed_docs.py::_target_meta`
now fail closed: a containment violation raises `path_escape` (never falls back);
a missing / unreadable / malformed target, or one whose frontmatter id disagrees
with the registry id, raises `frontmatter_corrupt`. Messages echo only the
operator-supplied target id (redact-after-classify) — no target title, scope,
path, or outside content is disclosed. Both `links add` and init refuse before
any mutation.

**Regression:** `test_capture.test_add_target_symlink_escape_is_path_escape_no_leak`,
`test_add_missing_target_document_is_frontmatter_corrupt`,
`test_add_target_id_mismatch_is_frontmatter_corrupt`,
`test_managed_docs.test_init_target_symlink_escape_is_path_escape`,
`test_init_missing_target_document_is_frontmatter_corrupt`,
`test_init_target_id_mismatch_is_frontmatter_corrupt`.

## 3. Transactional corrupt-registry recovery

**Root cause:** init eagerly `save_registry`'d the rebuild *before* validating the
requested init, so a corrupt registry + unknown target mutated `registry.json`
even though init failed, and a failure while saving that rebuild escaped as a raw
`OSError`.

**Fix:** the rebuild is now in memory only; targets, scope, containment,
collision, and document construction are validated first; on success the new
document and the complete (rebuilt) registry are written as the single final
transaction. `save_registry` is atomic (tmp+rename), so any pre-write failure
leaves the original registry bytes exactly. Registry-write failures surface as
`CaptureError("write_failed", ...)`; under `--json` exactly one structured error
envelope is emitted with no traceback or duplicate stderr.

**Regression:** `test_managed_docs.test_init_corrupt_registry_invalid_target_preserves_bytes`
(byte-level before/after), `test_init_corrupt_registry_save_failure_is_write_failed`,
`test_cli_init_corrupt_registry_invalid_target_json_one_envelope`,
`test_capture.test_cli_add_missing_registry_json_one_envelope`.

## 4. Complete rollback of newly created paths

**Root cause:** a failed managed-document creation unlinked the Markdown file but
left newly created parent directories behind.

**Fix:** `folio/managed_docs.py::_dirs_to_create` records exactly the directory
chain (deepest-first) between the output parent and the library root that does
not yet exist; on any handled rollback the operation removes only those
directories, only if empty, and never a pre-existing directory — leaving the
library filesystem equivalent to its pre-command state.

**Regression:** `test_managed_docs.test_init_registry_failure_after_doc_rolls_back_doc_and_created_dirs`
(nested default path), `test_init_preexisting_dirs_untouched_on_rollback` (custom
target directory).

## 5. Redaction failure

**Root cause:** the two D.5 verifier artifacts embedded the real machine path
`/Users/<username>/Developer/folio.love` in recorded commands.

**Fix:** replaced with `[REPO_ROOT]` / repository-relative commands in
`...-D.5-claude-sonnet-verifier.md` and `...-D.5-codex-verifier.md`, and
recomputed their `output_artifact_sha256` in the lifecycle receipt inventory.

**Scan criterion + result** (every file changed by PR #97 vs `origin/main`, 68
files):
- Actual machine paths matching `/Users/<name>/…`: **0**.
- Bare username `Jonathan_Oh`: **0**.
- OneDrive / CloudStorage / corpus tokens (client/engagement names): **0**.
- Credentials / private keys (real values; excludes the manifest's declared
  `forbidden_symbols`): **0**.
- Generic literal token `` `/Users/` `` used as a redaction-rule example or a
  `<op>` placeholder (NOT a machine path): **4** — in
  `...-B.1-gemini-adversarial.md` (a `/Users/<op>/…` illustrative placeholder in
  a review finding) and the field-validation `chat_log`/`prompt` (which describe
  the prohibition itself). These are intentional documentation of the forbidden
  token, not machine-specific paths.

## Field-validation rerun assessment

The disposable-corpus field validation exercised a **present, valid** registry
with **in-scope, non-symlinked** targets. None of the corrected code paths
(missing/corrupt registry, symlink-escape/malformed target, dir rollback) were on
the field-validation command paths, so the tested workflow's runtime behavior is
**unchanged**. Per the corrective-pass instruction, real-corpus validation was
**not** rerun; the original disposable-copy result stands and the source corpus
was not accessed.

## Re-verification

Full credential-free suite **2634 passed, 5 skipped**; focused capture /
managed-doc / graph / CLI / packaging suites green; all **14 frozen Tier-4 GT
scenarios** pass; `git diff --check` clean; markdown links valid; `scripts/llm-dev
verify` PASS; `gate-preflight --all` PASS; `verify-lifecycle
--mode provider-limited-fallback` = provider-limited INCOMPLETE (expected;
strict P3 not certified); `ontos doctor` 0 failures.
