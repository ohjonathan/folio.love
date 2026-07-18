#!/usr/bin/env python3
"""Deterministic oracle generator for the Tier 4 graph-traversal demand-validation package.

This is VALIDATION EVIDENCE, not runtime code. It is:
  - not part of the `folio` package (implements no product feature / CLI / schema),
  - not collected by pytest (no `test_` prefix; lives beside the repo's other
    validation tooling such as `tests/validation/build_corpus.py`),
  - dependency-free (standard library only).

It encodes the synthetic fixture corpus documented in
`docs/validation/tier4_graph_traversal_demand_report.md` and computes the exact
gold oracles for every scenario, so the report's `affected` / `path` sets are
*computed and reproducible* rather than hand-asserted. Run:

    python3 tests/validation/tier4_graph_traversal_demand_oracles.py

Traversal rules (from PR #89 / the ontology):
  - directions: depends_on = dependent->context; draws_from = consumer->source;
    impacts = interaction->space; supersedes = new->old; relates_to = symmetric;
    instantiates = instance->template (deferred).
  - `affected` default relations = depends_on + draws_from only (reverse traversal).
  - default exclusions for path/affected transit: flagged NON-SEED docs;
    digest-aggregation edges; cross-engagement nodes.
  - the active-engagement projection includes only docs in that engagement by default.
  - hub rule (fixture-local illustrative threshold): a NON-SEED node with >=5
    traversable dependents is reported but its onward expansion is suppressed;
    it REMAINS in the affected set.
"""
from collections import deque, OrderedDict

ENG_A = "clienta_ddq126"
ENG_G = "clienta_growth225"
ENG_B = "clientb_mktent124"
HUB_THRESHOLD = 5  # fixture-local, illustrative

# id -> (type, engagement, review_status, is_digest, title)
NODES = OrderedDict([
    ("clienta_ddq126_context_20260120_engagement", ("context", ENG_A, "clean", False, "Engagement charter")),
    ("clienta_ddq126_interview_20260213_01", ("interaction", ENG_A, "clean", False, "CTO interview — Jane Doe")),
    ("clienta_ddq126_interview_20260213_02", ("interaction", ENG_A, "clean", False, "CFO interview — John Roe")),
    ("clienta_ddq126_evidence_20260210_market-sizing", ("evidence", ENG_A, "clean", False, "Market sizing model")),
    ("clienta_ddq126_evidence_20260209_market-sizing-draft", ("evidence", ENG_A, "clean", False, "Market sizing model")),
    ("clienta_ddq126_analysis_20260215_investment-thesis", ("analysis", ENG_A, "clean", False, "Investment thesis")),
    ("clienta_ddq126_analysis_20260216_valuation", ("analysis", ENG_A, "clean", False, "Valuation analysis")),
    ("clienta_ddq126_deliverable_20260301_final-deck", ("deliverable", ENG_A, "clean", False, "Final DD deck")),
    ("clienta_ddq126_deliverable_20260228_draft-deck", ("deliverable", ENG_A, "clean", False, "Draft DD deck")),
    ("clienta_ddq126_digest_20260218_daily", ("analysis", ENG_A, "flagged", True, "Daily digest — 2026-02-18")),
    ("clienta_ddq126_analysis_20260217_risk-memo", ("analysis", ENG_A, "clean", False, "Risk memo")),
    ("clienta_ddq126_evidence_20260212_customer-refs", ("evidence", ENG_A, "flagged", False, "Customer reference calls")),
    ("clienta_ddq126_analysis_20260217_synergy-memo", ("analysis", ENG_A, "clean", False, "Synergy memo")),
    ("clienta_ddq126_analysis_20260217_ops-memo", ("analysis", ENG_A, "clean", False, "Ops memo")),
    ("clienta_ddq126_deliverable_20260220_steerco-update", ("deliverable", ENG_A, "clean", False, "SteerCo update")),
    ("clienta_ddq126_evidence_20260205_pricing-a", ("evidence", ENG_A, "clean", False, "Pricing benchmark A")),
    ("clienta_ddq126_evidence_20260204_pricing-b", ("evidence", ENG_A, "clean", False, "Pricing benchmark B")),
    ("ref_dd-interview-guide-template", ("reference", None, "clean", False, "DD interview guide template")),
    ("clienta_growth225_context_20250115_engagement", ("context", ENG_G, "clean", False, "Growth engagement charter")),
    ("clienta_growth225_analysis_20250420_market-hypothesis", ("analysis", ENG_G, "clean", False, "Market hypothesis")),
    ("clienta_growth225_evidence_20250410_tam", ("evidence", ENG_G, "clean", False, "TAM sizing")),
    ("clientb_mktent124_evidence_20241110_tam-model", ("evidence", ENG_B, "clean", False, "TAM model")),
])

# (source, relation, target)
EDGES = [
    # depends_on (dependent -> context)
    ("clienta_ddq126_analysis_20260215_investment-thesis", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_ddq126_analysis_20260216_valuation", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_ddq126_deliverable_20260301_final-deck", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_ddq126_analysis_20260217_risk-memo", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_ddq126_analysis_20260217_synergy-memo", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_ddq126_analysis_20260217_ops-memo", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_ddq126_deliverable_20260220_steerco-update", "depends_on", "clienta_ddq126_context_20260120_engagement"),
    ("clienta_growth225_analysis_20250420_market-hypothesis", "depends_on", "clienta_growth225_context_20250115_engagement"),
    # draws_from (consumer -> source)
    ("clienta_ddq126_analysis_20260215_investment-thesis", "draws_from", "clienta_ddq126_evidence_20260210_market-sizing"),
    ("clienta_ddq126_analysis_20260216_valuation", "draws_from", "clienta_ddq126_evidence_20260210_market-sizing"),
    ("clienta_ddq126_analysis_20260216_valuation", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_analysis_20260216_valuation", "draws_from", "clienta_ddq126_evidence_20260212_customer-refs"),
    ("clienta_ddq126_deliverable_20260301_final-deck", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_deliverable_20260301_final-deck", "draws_from", "clienta_ddq126_analysis_20260216_valuation"),
    ("clienta_ddq126_analysis_20260217_risk-memo", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_analysis_20260217_synergy-memo", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_analysis_20260217_ops-memo", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_deliverable_20260220_steerco-update", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_growth225_analysis_20250420_market-hypothesis", "draws_from", "clienta_growth225_evidence_20250410_tam"),
    # digest-aggregation draws_from (all from the flagged digest node)
    ("clienta_ddq126_digest_20260218_daily", "draws_from", "clienta_ddq126_evidence_20260210_market-sizing"),
    ("clienta_ddq126_digest_20260218_daily", "draws_from", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_digest_20260218_daily", "draws_from", "clienta_ddq126_analysis_20260216_valuation"),
    ("clienta_ddq126_digest_20260218_daily", "draws_from", "clienta_ddq126_analysis_20260217_risk-memo"),
    ("clienta_ddq126_digest_20260218_daily", "draws_from", "clienta_ddq126_analysis_20260217_synergy-memo"),
    ("clienta_ddq126_digest_20260218_daily", "draws_from", "clienta_ddq126_analysis_20260217_ops-memo"),
    # impacts (interaction -> space)
    ("clienta_ddq126_interview_20260213_01", "impacts", "clienta_ddq126_analysis_20260215_investment-thesis"),
    ("clienta_ddq126_interview_20260213_02", "impacts", "clienta_ddq126_analysis_20260215_investment-thesis"),
    # supersedes (new -> old)
    ("clienta_ddq126_evidence_20260210_market-sizing", "supersedes", "clienta_ddq126_evidence_20260209_market-sizing-draft"),
    ("clienta_ddq126_deliverable_20260301_final-deck", "supersedes", "clienta_ddq126_deliverable_20260228_draft-deck"),
    ("clienta_ddq126_evidence_20260205_pricing-a", "supersedes", "clienta_ddq126_evidence_20260204_pricing-b"),
    ("clienta_ddq126_evidence_20260204_pricing-b", "supersedes", "clienta_ddq126_evidence_20260205_pricing-a"),
    # relates_to (symmetric)
    ("clienta_ddq126_analysis_20260215_investment-thesis", "relates_to", "clienta_growth225_analysis_20250420_market-hypothesis"),
    ("clienta_ddq126_evidence_20260210_market-sizing", "relates_to", "clientb_mktent124_evidence_20241110_tam-model"),
    # instantiates (instance -> template, deferred)
    ("clienta_ddq126_interview_20260213_01", "instantiates", "ref_dd-interview-guide-template"),
    ("clienta_ddq126_interview_20260213_02", "instantiates", "ref_dd-interview-guide-template"),
]

DD = ("depends_on", "draws_from")


def eng(n):
    return NODES[n][1]


def flagged(n):
    return NODES[n][2] == "flagged"


def is_digest(n):
    return NODES[n][3]


def short(n):
    return n.split("_")[-1]


def dd_dependents(node):
    """Raw (src, rel) pairs where src --rel--> node and rel is a dependency edge."""
    return [(s, r) for (s, r, t) in EDGES if t == node and r in DD]


def traversable_dependents(node, seed, active_eng):
    """Dependents kept after default exclusions; also returns exclusion tallies."""
    kept, ex_digest, ex_flagged, ex_xeng = [], set(), set(), set()
    for (s, r) in dd_dependents(node):
        if is_digest(s):
            ex_digest.add(s)
        elif s != seed and flagged(s):
            ex_flagged.add(s)
        elif eng(s) != active_eng:
            ex_xeng.add(s)
        else:
            kept.append((s, r))
    return kept, ex_digest, ex_flagged, ex_xeng


def affected(seed, active_eng, hub_threshold=HUB_THRESHOLD):
    # scope gate: default projection includes only docs in the active engagement
    if eng(seed) != active_eng:
        return {"scope": "OUT_OF_SCOPE", "seed_engagement": eng(seed)}
    result, hubs = set(), set()
    ex_digest, ex_flagged, ex_xeng = set(), set(), set()
    q, visited = deque([seed]), {seed}
    while q:
        node = q.popleft()
        kept, ed, ef, ex = traversable_dependents(node, seed, active_eng)
        ex_digest |= ed; ex_flagged |= ef; ex_xeng |= ex
        # hub check (non-seed): count this node's own traversable dependents
        own, _, _, _ = traversable_dependents(node, node, active_eng)
        if node != seed and len(own) >= hub_threshold:
            hubs.add(node)
            continue  # keep node in result, suppress onward expansion
        for (s, _r) in kept:
            if s not in visited:
                visited.add(s); result.add(s); q.append(s)
    hidden = set()
    for h in hubs:
        own, _, _, _ = traversable_dependents(h, h, active_eng)
        for (s, _r) in own:
            if s not in result:
                hidden.add(s)
    return {"scope": "OK", "result": result, "hubs": hubs, "hidden_by_hub": hidden,
            "excluded_digest": ex_digest, "excluded_flagged": ex_flagged, "excluded_xeng": ex_xeng}


def _enumerate_paths(a, b, active_eng, edges):
    """Simple directed dependency paths a->...->b with NON-ENDPOINT transit exclusion
    (flagged / digest / cross-engagement). No endpoint gate — used both by the gated
    query and by the robustness negative-control."""
    paths = []

    def dfs(node, trail):
        if node == b:
            paths.append(list(trail)); return
        for (s, r, t) in edges:
            if s != node or r not in DD:
                continue
            if t in trail:
                continue
            if t != b and (flagged(t) or is_digest(t) or eng(t) != active_eng):
                continue
            dfs(t, trail + [t])

    dfs(a, [a])
    paths.sort(key=lambda p: (len(p), p))
    return paths


def directed_paths(a, b, active_eng, edges=EDGES, allow_cross=False):
    """Directed path query with an ENDPOINT scope gate: if either endpoint is outside the
    active engagement, refuse with OUT_OF_SCOPE unless cross-engagement is explicitly
    authorized. This is what makes GT-PATH-03 a genuine scope-exclusion test rather than an
    accident of the fixture having no path to the endpoint."""
    oos = [n for n in (a, b) if eng(n) != active_eng]
    if oos and not allow_cross:
        return {"scope": "OUT_OF_SCOPE", "oos_endpoints": oos,
                "oos_engagements": sorted({eng(n) for n in oos})}
    return {"scope": "OK", "paths": _enumerate_paths(a, b, active_eng, edges)}


def explain(node):
    outgoing = [(r, t) for (s, r, t) in EDGES if s == node]
    incoming = [(r, s) for (s, r, t) in EDGES if t == node]
    return outgoing, incoming


def resolve_title(title):
    return [n for n, v in NODES.items() if v[4] == title]


def supersedes_cycles():
    sup = {s: t for (s, r, t) in EDGES if r == "supersedes"}
    cycles = []
    for a, b in sup.items():
        if sup.get(b) == a and (b, a) not in cycles:
            cycles.append((a, b))
    return cycles


def engagements():
    return sorted({v[1] for v in NODES.values() if v[1] is not None})


def _p(label, value):
    print(f"  {label}: {value}")


def main():
    print("=" * 72)
    print("Tier 4 graph-traversal demand-validation — computed gold oracles")
    print(f"active engagement = {ENG_A}; hub threshold = {HUB_THRESHOLD}")
    print("=" * 72)

    print("\n[GT-AFF-01] affected(valuation)")
    r = affected("clienta_ddq126_analysis_20260216_valuation", ENG_A)
    _p("result", sorted(short(x) for x in r["result"]))
    _p("hubs", sorted(short(x) for x in r["hubs"]))
    _p("excluded_digest", sorted(short(x) for x in r["excluded_digest"]))

    print("\n[GT-AFF-02] affected(market-sizing)")
    r = affected("clienta_ddq126_evidence_20260210_market-sizing", ENG_A)
    _p("result", sorted(short(x) for x in r["result"]))
    _p("hubs (in result, expansion suppressed)", sorted(short(x) for x in r["hubs"]))
    _p("uniquely hidden behind hub", sorted(short(x) for x in r["hidden_by_hub"]))
    _p("excluded_digest_nodes", sorted(short(x) for x in r["excluded_digest"]))

    print("\n[GT-AFF-03] affected(customer-refs) — flagged seed")
    r = affected("clienta_ddq126_evidence_20260212_customer-refs", ENG_A)
    _p("result", sorted(short(x) for x in r["result"]))
    _p("excluded_digest_nodes", sorted(short(x) for x in r["excluded_digest"]))

    print("\n[GT-AFF-04] affected(ref_dd-interview-guide-template)")
    r = affected("ref_dd-interview-guide-template", ENG_A)
    _p("scope", r["scope"])
    _p("seed_engagement", r.get("seed_engagement"))
    ins = [(r_, s) for (r_, s) in explain("ref_dd-interview-guide-template")[1]]
    _p("inbound edges (none are dependency relations)", [(rl, short(s)) for rl, s in ins])

    FINAL = "clienta_ddq126_deliverable_20260301_final-deck"
    MS = "clienta_ddq126_evidence_20260210_market-sizing"
    TAM = "clienta_growth225_evidence_20250410_tam"

    print("\n[GT-PATH-01] path(final-deck -> market-sizing)")
    r = directed_paths(FINAL, MS, ENG_A)
    _p("scope", r["scope"])
    ps = r["paths"]
    for p in ps:
        print("   ", " -> ".join(short(x) for x in p))
    _p("total_path_count", len(ps))
    _p("representative (shortest)", " -> ".join(short(x) for x in ps[0]) if ps else None)
    _p("alternate_path_count", max(0, len(ps) - 1))

    print("\n[GT-PATH-02] path(market-sizing -> final-deck)")
    r = directed_paths(MS, FINAL, ENG_A)
    _p("scope", r["scope"])
    _p("total_path_count", len(r["paths"]))
    _p("result", "NO DIRECTED PATH" if not r["paths"] else [[short(x) for x in p] for p in r["paths"]])

    print("\n[GT-PATH-03] path(final-deck -> growth225 tam)  [cross-engagement endpoint]")
    r = directed_paths(FINAL, TAM, ENG_A)
    _p("scope", r["scope"])
    _p("out_of_scope_endpoints", [short(x) for x in r.get("oos_endpoints", [])])
    _p("out_of_scope_engagements", r.get("oos_engagements"))
    # robustness: prove the refusal is the scope gate, not the absence of an edge
    forbidden = (FINAL, "draws_from", TAM)  # a DIRECT cross-engagement dependency edge
    demo_edges = EDGES + [forbidden]
    ungated = _enumerate_paths(FINAL, TAM, ENG_A, demo_edges)
    gated = directed_paths(FINAL, TAM, ENG_A, demo_edges)
    _p("robustness: ungated paths WITH forbidden edge", [[short(x) for x in p] for p in ungated])
    _p("robustness: gated result WITH forbidden edge", gated["scope"])

    print("\n[GT-EXP-01] explain(investment-thesis)")
    out, inc = explain("clienta_ddq126_analysis_20260215_investment-thesis")
    _p("outgoing", [(r, short(t)) for r, t in out])
    _p("incoming", [(r, short(s)) for r, s in inc])

    print("\n[GT-EXP-02] explain(customer-refs)")
    out, inc = explain("clienta_ddq126_evidence_20260212_customer-refs")
    _p("outgoing", [(r, short(t)) for r, t in out])
    _p("incoming", [(r, short(s)) for r, s in inc])

    print("\n[GT-EXP-03] resolve title 'Market sizing model'")
    _p("candidates", [short(x) for x in resolve_title("Market sizing model")])

    print("\n[GT-EXP-04] explain(draft-deck)")
    out, inc = explain("clienta_ddq126_deliverable_20260228_draft-deck")
    _p("outgoing", [(r, short(t)) for r, t in out])
    _p("incoming", [(r, short(s)) for r, s in inc])

    print("\n[GT-XCUT-01] active-engagement resolver (no active engagement set)")
    engs = engagements()
    _p("candidate_engagements", engs)
    _p("decision", "REFUSE (>1 candidate)" if len(engs) > 1 else "resolve one")

    print("\n[GT-XCUT-02] explain(market-sizing) — cross-client relates_to")
    out, inc = explain("clienta_ddq126_evidence_20260210_market-sizing")
    _p("outgoing", [(r, short(t)) for r, t in out])
    _p("incoming", [(r, short(s)) for r, s in inc])

    print("\n[GT-XCUT-03] supersedes cycle detection")
    _p("cycles", [(short(a), short(b)) for a, b in supersedes_cycles()])


if __name__ == "__main__":
    main()
