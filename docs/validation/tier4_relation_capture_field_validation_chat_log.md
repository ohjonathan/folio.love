# Tier-4 Field Validation Chat Log — Relation-Capture Operations

## Platform exception summary

This validation ran inside a single Claude Code orchestration session that also
authored the deliverable. The platform cannot export the raw agent transcript as
a file without risking inclusion of confidential corpus content (real client and
engagement names, document titles, and ids from the authorized capture vault).
Per the repository's `AGENTS.md` chat-log platform exception, this artifact is a
**decision-and-rationale summary**. The raw interaction remains in the Claude
session and was not copied into the repository; no corpus content is reproduced
here.

## Decisions and rationale

1. **Confidentiality-first aliasing.** Because the corpus contains real client
   engagements, the field-validation orchestrator built an in-memory
   real→alias map (`C##`/`E##`/`D####`/`A##`) and sanitized every captured
   command output before anything was printed or written. A post-run redaction
   scan for known real tokens and for `/Users/`, OneDrive, and `*.md` path
   fragments returned zero hits. The alias map was never written to git and was
   deleted with the disposable copy.

2. **Disposable copy, never the original.** The original was snapshotted
   (sha256 of 1213 files), copied to `/private/tmp`, and proven symlink-free and
   non-escaping before any mutation. Every mutating command targeted only the
   copy via a copy-local `folio.yaml`. The original was re-hashed afterward and
   was byte-identical.

3. **Engagement selection.** The corpus is a pre-curation vault with no native
   dependency edges, so the run *created* managed analyses/deliverables and
   authored edges among them and real documents. The largest same-client
   engagement (69 docs) was chosen so scope stayed within one client/engagement.

4. **Flagged workflow is expected, not a bug.** Newly created managed documents
   are `review_status: flagged` by design, so every `links add` whose source was
   a created document required `--include-flagged`. This was exercised
   deliberately and matches the documented flagged-workflow note — it is the
   realistic operator path, not an obstacle.

5. **Cross-engagement not forced.** No same-client second engagement existed in
   the corpus, so rather than fabricate one, the cross-engagement behavior was
   left to the automated test suite and reported honestly as not-corpus-covered.
   The cross-client refusal *was* exercised on a real different-client document
   and confirmed to leak no target metadata.

6. **Read-only proven, not assumed.** The disposable library was hashed before
   and after the graph queries to prove `explain`/`path`/`affected` write
   nothing, rather than relying on the code contract alone.

7. **No demand claim.** Results were framed strictly as workflow/behavioral
   validation. The run does not assert product demand, semantic accuracy, or
   production readiness; the demand signal remains NOT EVALUATED and accepted.

## Dead ends / notes

- The default (non-`--include-flagged`) `graph affected D0001` returned 0 while
  the `--include-flagged` run returned 3. This is the intended frozen v1.7
  flagged-exclusion behavior (unchanged by this slice), since the created
  dependents are flagged — confirmed expected, not a regression.
- No command produced an unhandled traceback; the earlier D.2 adversarial
  crash path (malformed registry row) was already fixed in D.4 and did not recur.
