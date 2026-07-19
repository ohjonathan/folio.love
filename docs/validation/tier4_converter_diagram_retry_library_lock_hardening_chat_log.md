---
id: tier4_converter_diagram_retry_library_lock_hardening_chat_log
deliverable_id: converter-diagram-retry-library-lock-hardening
tier: 4
role: chat-log
status: completed
---

# Chat log — converter diagram-retry library-lock hardening

## Platform exception (per AGENTS.md § Validation Run Documentation Standard)

This run was driven through the Claude Code agent harness, which does not export
the raw human–AI transcript as a file artifact. Per the documented platform
exception, this is a decision-and-rationale summary substituted for the raw
transcript. The raw interaction is preserved in the operator's local Claude Code
session history (not exported here to avoid committing machine paths, usernames,
or other unredacted session material).

## Decisions and rationale (journey, including alternatives weighed)

1. **Lock placement — inside the method vs. at the call site.** Chose to wrap
   the whole body of `_refresh_deck_diagram_flags` rather than the call at
   `convert_diagrams`. Rationale: it makes "re-read inside the lock" automatic
   (the method does all its own reads) and lets the regression tests drive the
   method directly. Provider/extraction/render work in `convert_diagrams` stays
   outside the lock.

2. **Reuse vs. new transaction helper.** Considered importing
   `capture._apply_write`. Rejected: it is a `_`-private cross-module helper that
   drags in `CaptureError`/envelope semantics the `convert` command deliberately
   does not use — an unstable dependency. Considered consolidating the repo's
   seven existing `_atomic_write*` copies into a shared module. Rejected as an
   unrelated refactor for a focused hardening. Chose a small local helper pair
   mirroring the proven correctness, and logged the consolidation as follow-up.

3. **Rollback fidelity.** Early framing used the decoded `read_text` string for
   the snapshot; corrected to snapshot **raw bytes** (`read_bytes`) because
   `read_text` newline-translation would make a "byte-identical" rollback claim
   false. The regression asserts `read_bytes() == before`.

4. **CLI error surface.** Considered migrating `convert` to the JSON envelope.
   Rejected as scope creep; the command has never used the envelope. Chose an
   explicit `except LibraryLockError` clause printing `✗ {e}` to stderr with no
   traceback — matching the sibling lock-wrapped commands. Used `err=True` to
   match `convert`'s own error branches.

5. **Deterministic "re-read inside lock" proof.** Rather than a thread race,
   monkeypatched `library_lock` with a context manager that injects an unrelated
   frontmatter change on entry, then asserted the change survived — which is only
   possible if the method reads after acquiring the lock.

6. **Review mode.** External Codex/Gemini strict-P3 seats are route-blocked by
   `.llm-dev/routes.yaml`. Rather than force cross-provider transmission (a
   policy breach) or fake receipts, ran the review as an isolated Claude-family
   adversarial lens and recorded the provider-limited fallback honestly;
   `verify-lifecycle` reports the lifecycle incomplete on purpose. Maintainer
   review is the gate.

7. **Scope discipline.** `ontos activate` regenerated the context map as a side
   effect; restored it to baseline so the map's unrelated doc-count churn does
   not ride along in this hardening PR. No package version, tag, or publication
   touched.

## Dead ends / corrections

- The `Ontos_Context_Map.md` regeneration was initially staged implicitly by
  activation; recognized as out-of-scope churn and reverted before any commit.
- Initial mental model of "always writes the deck then conditionally the
  registry" was preserved deliberately: the unregistered-id branch still writes
  the deck only, matching prior behavior (covered by a dedicated test).
