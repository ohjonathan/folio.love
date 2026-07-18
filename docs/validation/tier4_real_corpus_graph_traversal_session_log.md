---
id: tier4_real_corpus_graph_traversal_session_log
title: "Tier 4 Real-Corpus Graph-Traversal Demand Validation — Session Log"
type: validation_session_log
status: complete
created: 2026-07-17
review_status: clean
---

# Session Log — Tier 4 Real-Corpus Graph-Traversal Demand Validation

## Recording policy

Commands are recorded verbatim except: the literal corpus path is redacted to
`$CORPUS_ROOT`; any output containing real ids, titles, client names, relation
targets, or PII is replaced by sanitized aggregates or aliases (`D####`/`E##`/
`C##`). No credentials were used or printed. `$CORPUS_ROOT` = the
approved cloud-storage corpus path (redacted). `$FOLIO` = the local `folio.love`
repository root. `$SCRATCH` = the session scratchpad (outside git).

## Chronological actions

| # | Action / command | Result / exit |
|---|---|---|
| 1 | Read governing specs in `$FOLIO` (PR #89 `graphify_lessons_for_folio.md`; PR #90 `tier4_graph_traversal_demand_{report,prompt,session_log,chat_log}.md` + `tier4_graph_traversal_demand_oracles.py`; ontology architecture; PRD) | ok |
| 2 | Probe corpus access (`ls`/`find`/`stat` on `$CORPUS_ROOT`) | **EPERM** — enumerate/read blocked |
| 3 | Re-probe with sandbox disabled; `python3 os.listdir`; parent dir | **EPERM** (OS-level macOS TCC, not sandbox) |
| 4 | Determine host app (`ps` ancestry) | `/Applications/Claude.app` |
| 5 | Paused; operator granted Full Disk Access to Claude + relaunched | — |
| 6 | Re-probe access: `ls "$CORPUS_ROOT"`; `wc -l README.md`; `python3 os.listdir` | **OK** (5 entries) |
| 7 | `git rev-parse --abbrev-ref HEAD` | `main` |
| 8 | `ontos activate` | rc=0 — `usable_with_warnings`, 535 docs; `Loaded: [doc_02_product_requirements_document, doc_04_implementation_roadmap, folio_ontology_architecture, doc_06_prioritization_matrix, tier3_kickoff_checklist]` |
| 9 | `scripts/llm-dev doctor` | **rc=1** (expected — framework submodule not checked out; see Failure analysis) |
| 10 | `git checkout -b docs/tier4-real-corpus-graph-traversal-demand` | rc=0 |
| 11 | Read corpus governing files: `$CORPUS_ROOT/README.md`, `$CORPUS_ROOT/folio.yaml` | ok — "tooling shipped; corpus quarantined"; Folio config (env-ref API key, never printed) |
| 12 | Enumerate `$CORPUS_ROOT/library` top level; locate `registry.json` (245 KB) | ok — multi-client library |
| 13 | `python3 $SCRATCH/probe_registry.py` (schema-only) | ok — `registry.json` = 145 `decks` (interaction/correspondence), no relation fields |
| 14 | `python3 $SCRATCH/probe_frontmatter.py` (keys + enum tallies) | ok — types entity/diagram/interaction/evidence/correspondence; relations: `impacts` present, others absent |
| 15 | `grep -rIl` relation tokens across `library/*.md` and `*.json` | `depends_on/draws_from/relates_to/instantiates = 0 files`; `impacts` present; `supersedes` 2 files |
| 16 | `python3 $SCRATCH/inventory.py` (aliased inventory) | rc=0 — see receipt; wrote `aliased_graph.json`, `alias_map.json`, `scenario_seeds.json` |
| 17 | `python3 $SCRATCH/confirm_relations.py` (present vs populated) | rc=0 — populated: impacts 10 (8 docs), supersedes 1; deps 0 |
| 18 | Search authorization + operator-question evidence (corpus filename patterns; `folio.love` grep) | none found (only prior PR #90 package + entity docs named "retention"/"nda") |
| 19 | `python3 $SCRATCH/build_fixture.py` | rc=0 — wrote sanitized aliased `fixture.json` (16 nodes, 10 edges) |
| 20 | `python3 $SCRATCH/tier4_real_corpus_graph_traversal_oracles.py` | **rc=0 — 22/22 invariants pass** (incl. fixture-scope reconciliation added in PR #91 review) |
| 21 | Determinism: run twice, `diff` | identical |
| 22 | Self-check negative test: tampered fixture (`D0572` engagement E02→E01) | **rc=1**, 4 invariants failed (as designed) |
| 23 | folio CLI availability (`python3 -c "import folio"`); corpus `.obsidian`/Dataview presence | folio importable; `.obsidian` absent; no Dataview |
| 24 | Copy validator + fixture → `$FOLIO/tests/validation/`; run committed copy | rc=0 |
| 25 | Write four artifacts under `$FOLIO/docs/validation/` | ok |
| 26 | Privacy/quality gates (redaction sweep, links, `git diff --check`, determinism re-diff, ontos map/doctor) | see Step 7 in report / gates below |
| 27 | Delete temp alias mapping + sensitive scratch | confirmed (below) |

## Failure analysis

### `scripts/llm-dev doctor` non-zero (rc=1)
Expected and recorded, not worked around. FAIL causes: `framework checkout
missing: .llm-dev/framework`; framework scripts/wrapper missing. Root cause: the
llm-dev-framework git submodule is intentionally not checked out (tenant policy
blocks pulling the third-party framework repo). Consistent with the prior Tier 4
run. Command tooling PASS: git, bash, python3, check-jsonschema; worker CLIs
claude/codex/gemini PASS. This run is documentation + a standalone stdlib script;
no framework-managed deliverable was produced.

### Corpus access blocked (macOS TCC)
Initial `ls`/`find`/`open` on `$CORPUS_ROOT` returned `Operation not permitted`
even with the sandbox disabled and for a single known file — OS-level Full Disk
Access, not the Claude sandbox. Resolved by the operator granting Full Disk
Access to `/Applications/Claude.app` and relaunching. No workaround attempted; no
corpus content was read before the grant.

### Push policy
No push, branch publish, PR, or issue was attempted. The machine-level git-guard
(blocks pushes to public GitHub repos) was **not** engaged and **not** bypassed.
Work remains on the local branch `docs/tier4-real-corpus-graph-traversal-demand`.

## Credential and temporary-file record

- **Credentials:** none used or printed. `folio.yaml` references API keys only by
  env var (`ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`); values were never read.
- **Temporary files (in `$SCRATCH`, outside git):** `probe_registry.py`,
  `probe_frontmatter.py`, `probe_impacts_shape.py`, `debug_parse.py`,
  `confirm_relations.py`, `inventory.py`, `build_fixture.py`, `make_tamper.py`,
  `aliased_graph.json`, `fixture.json`, `scenario_seeds.json`,
  `inventory_receipt.txt`, `validator_receipt.txt`, `run1.txt`, `run2.txt`,
  `tamper/`, and — critically — **`alias_map.json`** (the only real-id↔alias
  mapping).
- **Deletion:** `alias_map.json` and all sensitive scratch files were deleted at
  completion. Confirmation is recorded here without revealing their contents. The
  committed artifacts contain only aliases and sanitized aggregates.

## Oracle-generator receipt (sanitized, deterministic)

`$ python3 tests/validation/tier4_real_corpus_graph_traversal_oracles.py`

```
== TIER 4 REAL-CORPUS GRAPH-TRAVERSAL VALIDATOR (sanitized, aliased) ==
active engagement = E01 | hub threshold = 5 (synthetic control only)

-- corpus aggregate profile (from committed fixture) --
  clients                                    ["C01", "C02", "C03", "C04", "C05"]
  corpus_edges_total                         11
  dependency_edges_depends_on_plus_draws_from 0
  digest_documents                           0
  documents_total                            575
  duplicate_title_groups                     6
  edges_by_relation                          {"impacts": 10, "supersedes": 1}
  edges_in_fixture_resolved_subset           10
  engagements                                ["E01", "E02"]
  flagged_documents                          116
  review_status                              {"clean": 28, "flagged": 116}
  types                                      {"correspondence": 3, "diagram": 212, "entity": 219, "evidence": 16, "interaction": 125}
  unresolved_targets                         1

-- FIXTURE SCOPE: aggregate=full corpus (11 edges, 1 unresolved target(s)); nodes/edges=resolved subset (10 edges) --

-- SYNTHETIC CONTROLS (labelled; prove method code; NOT real evidence) --
  [see invariant results below]

-- REAL-CORPUS SCENARIOS (aliased; defensible subset only) --
  GT-R-EXP-01 explain D0214: exists=True review_status=flagged outgoing=0 incoming=0
  GT-R-EXP-02 resolve ambiguous title-group TG01: AMBIGUOUS candidates=2 traversed=False
  GT-R-EXP-03 [WEAKENER] explain D0216: incoming supersedes=1 (answerable by a plain backlink today)
  GT-R-PATH-01 path D0214->D0215: scope=OK paths=0 (ordinary disconnection; dep edges=0)
  GT-R-PATH-02 path D0214->D0572: scope=OUT_OF_SCOPE | neg-control ungated_paths=1 gated_scope=OUT_OF_SCOPE
  GT-R-AFF-01 affected seed=D0572 (eng E02) active=E01: scope=OUT_OF_SCOPE
  GT-R-AFF-02 affected seed=D0214 active=E01: scope=OK affected=0 hidden=0 excl(d/f/x)=0/0/0
  GT-R-XCUT-01 resolver refusal: engagement candidates=['E01', 'E02']
  GT-R-XCUT-02 relation-awareness D0243: impacts_out=2 but affected(dep)=0 (impacts not a dependency edge)

-- INVARIANT RESULTS --
  [PASS] Fixture scope reconciliation: len(edges) == corpus_edges - unresolved_targets
  [PASS] SYN affected hub-suppression set
  [PASS] SYN hub retained in-set
  [PASS] SYN hidden-behind-hub = 6
  [PASS] SYN excluded digest/flag/xeng = 1/1/1
  [PASS] SYN exclusion-count consistency (kept+excl == candidates)
  [PASS] SYN flagged-SEED allowed (not refused)
  [PASS] SYN direction preserved (fwd path exists, reverse empty)
  [PASS] SYN explain separates in/out
  [PASS] SYN negative control: ungated finds forbidden path
  [PASS] SYN negative control: gated refuses (scope gate, not edge-absence)
  [PASS] GT-R-EXP-01 exact resolve + flagged surfaced
  [PASS] GT-R-EXP-02 ambiguity refuses w/ >=2 candidates, no traversal
  [PASS] GT-R-EXP-03 supersedes backlink present
  [PASS] GT-R-PATH-01 disconnection = OK + empty (not refusal)
  [PASS] GT-R-PATH-02 cross-engagement endpoint refusal
  [PASS] GT-R-PATH-02 neg-control: ungated finds injected edge, gated refuses
  [PASS] GT-R-AFF-01 out-of-scope seed refuses
  [PASS] GT-R-AFF-02 in-scope empty affected (dep edges=0), exclusions=0
  [PASS] GT-R-XCUT-01 resolver enumerates >=2 engagements
  [PASS] GT-R-XCUT-02 impacts disclosed in explain but excluded from dependency traversal
  [PASS] Determinism: identical outputs across two runs

invariants: 22 passed / 0 failed
```

## Final handoff boundary

Stopped at the no-publish boundary: no push, PR, issue, or publication. Artifacts
are local, on branch `docs/tier4-real-corpus-graph-traversal-demand`, awaiting
local review. Verdict `NOT EVALUATED`; no specification or implementation
authorized.
