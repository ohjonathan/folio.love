# Tier-4 Field Validation Prompt — Relation-Capture Operations

## Objective

Exercise the complete operator relation-capture workflow (`folio analysis init`
/ `folio deliverable init` → `folio links add` / `folio links remove` →
`folio graph explain` / `path` / `affected`) against a disposable copy of the
authorized local corpus, and report it strictly as workflow/behavioral
validation.

## Authorized corpus

`[AUTHORIZED_LOCAL_CORPUS]` — authorized for local, read-only inspection and
validation **through a disposable copy only**. The original must never be
modified.

## Workspace safety protocol

1. Capture a scratch-only pre-run integrity snapshot (sha256 of every file) of
   the original corpus.
2. Copy the corpus into a fresh directory under `/private/tmp`.
3. Before any mutation, prove that no file or directory in the disposable copy
   is a symlink or otherwise resolves back into the original corpus.
4. Run every mutating Folio command only against the disposable copy.
5. After validation, compare the original with the pre-run snapshot and prove it
   is unchanged.
6. Do not commit the disposable copy, integrity manifests, alias maps, raw
   output, or corpus data.
7. Delete scratch alias maps and sensitive intermediate files when finished; do
   not use broad destructive cleanup commands.

If the original contains pre-existing changes, record only an aggregate
unchanged-before/after result.

## Evidence boundary (sanitization)

Committed artifacts may contain only sanitized aggregates and aliases
(`D####` document, `A##` created document, `E##` engagement, `C##` client). They
must not contain: `/Users/` paths; OneDrive/cloud-storage paths; client or
engagement names; source filenames; document titles; canonical corpus ids;
excerpts or paraphrases attributable to a specific document; PII; credentials;
an alias-to-path or alias-to-id map; or corpus content. The corpus path is
represented here as `[AUTHORIZED_LOCAL_CORPUS]`. Scan every staged file and added
diff line for leakage before committing. If the platform cannot export the raw
transcript, the chat-log artifact uses the permitted decision-and-rationale
summary and states that the raw transcript remains in the Claude session.

## Scenario (within one representative same-client engagement)

- Create at least two managed analysis documents and at least one managed
  deliverable.
- Author at least eight canonical edges across `depends_on` and `draws_from`,
  using both initialization options and `folio links add`.
- Exercise an idempotent add.
- Exercise `folio links remove`, verify graph results change, then restore the
  edge.
- Exercise the flagged-input opt-in.
- Run `graph explain` on an operator-authored edge.
- Run a directed `graph path` spanning at least two hops.
- Run `graph affected` from an upstream input.
- Show default flagged exclusion and explicit `--include-flagged` behavior.
- Exercise same-client cross-engagement behavior only if the corpus provides a
  safe representative case.
- Hash relevant files before and after all graph commands to prove those
  commands are read-only.
- Exercise both human-readable and JSON modes.

Semantic edge selection must be based on an operator-reviewed reading of the
disposable documents. Report it only as workflow and behavioral validation; do
not claim it proves product demand, broad semantic accuracy, or production
readiness.

## Required artifacts (validation quartet)

`docs/validation/tier4_relation_capture_field_validation_{report,session_log,chat_log,prompt}.md`.
