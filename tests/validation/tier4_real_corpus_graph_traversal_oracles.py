#!/usr/bin/env python3
"""Tier 4 REAL-CORPUS graph-traversal demand VALIDATOR (deterministic, stdlib-only).

This is the demand-validation method exercised against a REAL Folio corpus, using
only a committed, sanitized, ALIASED fixture (no real ids/titles/relations/names).

Unlike the PR #90 oracle *printer*, this script SELF-CHECKS every invariant and
exits NON-ZERO on any violation. It:
  * reads the committed aliased fixture (tier4_real_corpus_graph_traversal_fixture.json);
  * enforces endpoint + transit scope rules;
  * distinguishes an OUT_OF_SCOPE refusal from ordinary graph disconnection;
  * includes a NEGATIVE CONTROL proving scope enforcement (not edge-absence);
  * preserves relation direction; exposes excluded-node counts;
  * proves the traversal / hub-suppression / digest+flag-exclusion CODE is correct
    using a small, clearly-labelled SYNTHETIC control graph — because the real
    corpus contains 0 dependency edges and cannot exercise those paths;
  * emits deterministic, sorted, sanitized output; fails non-zero on violation.

Run:  python3 tier4_real_corpus_graph_traversal_oracles.py   (exit 0 = all invariants hold)
"""
import json
import os
import sys
from collections import deque

DEP = ("depends_on", "draws_from")   # default path/affected relation set
HUB_THRESHOLD = 5                    # illustrative; NOT a product constant

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "tier4_real_corpus_graph_traversal_fixture.json")


class Graph:
    def __init__(self, nodes, edges):
        self.n = dict(nodes)
        self.e = [list(x) for x in edges]

    def eng(self, x):
        return self.n.get(x, {}).get("engagement", "") or ""

    def flagged(self, x):
        return self.n.get(x, {}).get("review_status") == "flagged"

    def is_digest(self, x):
        return bool(self.n.get(x, {}).get("is_digest"))

    def out_edges(self, x, rels=None):
        return sorted([(r, t) for (s, r, t) in self.e if s == x and (rels is None or r in rels)])

    def in_edges(self, x, rels=None):
        return sorted([(r, s) for (s, r, t) in self.e if t == x and (rels is None or r in rels)])


def explain(g, node):
    return {"node": node, "exists": node in g.n, "attrs": g.n.get(node, {}),
            "outgoing": g.out_edges(node), "incoming": g.in_edges(node)}


def resolve_group(g, group):
    cands = sorted([x for x, a in g.n.items() if a.get("title_group") == group])
    if len(cands) > 1:
        return {"resolution": "AMBIGUOUS", "candidates": cands, "traversed": False}
    return {"resolution": ("OK" if cands else "NOT_FOUND"), "candidates": cands, "traversed": False}


def _enumerate_paths(g, a, b, active, edges=None):
    """Simple directed dependency paths; NON-ENDPOINT transit exclusion only
    (endpoint b is exempt). Cycle-safe. Shared by the gated query and the
    ungated negative control."""
    E = g.e if edges is None else [list(x) for x in edges]
    adj = {}
    for (s, r, t) in E:
        if r in DEP:
            adj.setdefault(s, []).append(t)
    out, stack = [], [(a, [a])]
    while stack:
        cur, path = stack.pop()
        if cur == b:
            out.append(path)
            continue
        for t in sorted(adj.get(cur, [])):
            if t in path:
                continue
            if t != b and (g.flagged(t) or g.is_digest(t) or (g.eng(t) and g.eng(t) != active)):
                continue
            stack.append((t, path + [t]))
    out.sort(key=lambda p: (len(p), p))
    return out


def directed_paths(g, a, b, active, edges=None, allow_cross=False):
    """ENDPOINT scope gate fires BEFORE traversal -> OUT_OF_SCOPE refusal, which
    is distinct from an empty {OK, []} (ordinary disconnection)."""
    oos = [n for n in (a, b) if g.eng(n) and g.eng(n) != active]
    if oos and not allow_cross:
        return {"scope": "OUT_OF_SCOPE", "oos_endpoints": sorted(oos),
                "oos_engagements": sorted({g.eng(n) for n in oos})}
    paths = _enumerate_paths(g, a, b, active, edges)
    return {"scope": "OK", "paths": paths, "representative": (paths[0] if paths else None),
            "alternate_path_count": max(0, len(paths) - 1)}


def traversable_dependents(g, node, seed, active):
    """Reverse dependents over DEP with default transit exclusions. Flagged SEED
    is exempt (flagged-seed allowed); flagged non-seed transit is excluded."""
    kept, ex_d, ex_f, ex_x = [], [], [], []
    for (s, r, t) in g.e:
        if r in DEP and t == node:
            if g.is_digest(s):
                ex_d.append(s)
            elif s != seed and g.flagged(s):
                ex_f.append(s)
            elif g.eng(s) and g.eng(s) != active:
                ex_x.append(s)
            else:
                kept.append(s)
    return sorted(set(kept)), sorted(set(ex_d)), sorted(set(ex_f)), sorted(set(ex_x))


def affected(g, seed, active, hub_threshold=HUB_THRESHOLD):
    """Seed scope gate; reverse BFS over DEP; hub suppression keeps the hub node
    in-set but stops onward expansion and discloses hidden dependents."""
    if g.eng(seed) and g.eng(seed) != active:
        return {"scope": "OUT_OF_SCOPE", "seed_engagement": g.eng(seed)}
    result, hubs, hidden = set(), set(), set()
    exd = exf = exx = 0
    q, seen = deque([seed]), {seed}
    while q:
        cur = q.popleft()
        kept, ed, ef, ex = traversable_dependents(g, cur, seed, active)
        exd += len(ed); exf += len(ef); exx += len(ex)
        for s in kept:
            if s == seed or s in result:
                continue
            result.add(s)
            deps_of_s, _, _, _ = traversable_dependents(g, s, seed, active)
            if len(deps_of_s) >= hub_threshold:
                hubs.add(s)
                for h in deps_of_s:
                    hidden.add(h)
            elif s not in seen:
                seen.add(s)
                q.append(s)
    return {"scope": "OK", "affected": sorted(result), "hubs": sorted(hubs),
            "hidden_by_hub": sorted(hidden - result),
            "excluded_digest": exd, "excluded_flagged": exf, "excluded_xeng": exx}


def engagements(g):
    return sorted({a["engagement"] for a in g.n.values() if a.get("engagement")})


# ---------------- SYNTHETIC control graph (clearly labelled; NOT real evidence) --------------
# Proves the traversal/hub/exclusion/scope CODE is correct on a dependency graph
# the real corpus does NOT contain (real dependency edges = 0).
SYN_NODES = {
    "SYN_SEED": {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_MID":  {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_HUB":  {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_H1":   {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_H2":   {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_H3":   {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_H4":   {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_H5":   {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_H6":   {"engagement": "SYN_A", "review_status": "clean", "is_digest": False},
    "SYN_DIG":  {"engagement": "SYN_A", "review_status": "flagged", "is_digest": True},
    "SYN_FLAG": {"engagement": "SYN_A", "review_status": "flagged", "is_digest": False},
    "SYN_XENG": {"engagement": "SYN_B", "review_status": "clean", "is_digest": False},
}
SYN_EDGES = [
    ["SYN_MID", "depends_on", "SYN_SEED"],
    ["SYN_HUB", "depends_on", "SYN_SEED"],
    ["SYN_H1", "depends_on", "SYN_HUB"],
    ["SYN_H2", "depends_on", "SYN_HUB"],
    ["SYN_H3", "depends_on", "SYN_HUB"],
    ["SYN_H4", "depends_on", "SYN_HUB"],
    ["SYN_H5", "depends_on", "SYN_HUB"],
    ["SYN_H6", "depends_on", "SYN_HUB"],
    ["SYN_DIG", "draws_from", "SYN_SEED"],
    ["SYN_FLAG", "depends_on", "SYN_SEED"],
    ["SYN_XENG", "depends_on", "SYN_SEED"],
]


def run():
    checks = []  # (name, ok, detail)

    def ck(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    fx = json.load(open(FIXTURE))
    gr = Graph(fx["nodes"], fx["edges"])
    seeds = fx["seeds"]
    active = seeds["active_engagement"]
    gs = Graph(SYN_NODES, SYN_EDGES)

    out = []

    def P(s=""):
        out.append(s)

    P("== TIER 4 REAL-CORPUS GRAPH-TRAVERSAL VALIDATOR (sanitized, aliased) ==")
    P("active engagement = %s | hub threshold = %d (synthetic control only)" % (active, HUB_THRESHOLD))
    P("")
    P("-- corpus aggregate profile (from committed fixture) --")
    for k in sorted(fx["aggregate"]):
        P("  %-42s %s" % (k, json.dumps(fx["aggregate"][k], sort_keys=True)))
    P("")

    # ---------- FIXTURE SCOPE CONSISTENCY (addresses PR #91 review) ----------
    # `aggregate` is full-corpus scope; `nodes`/`edges` are the resolved subset.
    # Reconcile the two so the corpus-scope impacts count (incl. unresolved
    # targets) cannot silently diverge from the resolved edges the validator runs.
    agg = fx["aggregate"]
    corpus_edges = sum(agg["edges_by_relation"].values())
    unresolved = agg.get("unresolved_targets", 0)
    P("-- FIXTURE SCOPE: aggregate=full corpus (%d edges, %d unresolved target(s)); nodes/edges=resolved subset (%d edges) --"
      % (corpus_edges, unresolved, len(gr.e)))
    ck("Fixture scope reconciliation: len(edges) == corpus_edges - unresolved_targets",
       len(gr.e) == corpus_edges - unresolved, "%d == %d - %d" % (len(gr.e), corpus_edges, unresolved))
    P("")

    # ---------- SYNTHETIC CONTROLS (prove the code) ----------
    P("-- SYNTHETIC CONTROLS (labelled; prove method code; NOT real evidence) --")
    aff = affected(gs, "SYN_SEED", "SYN_A")
    ck("SYN affected hub-suppression set", aff["affected"] == ["SYN_HUB", "SYN_MID"], str(aff["affected"]))
    ck("SYN hub retained in-set", aff["hubs"] == ["SYN_HUB"], str(aff["hubs"]))
    ck("SYN hidden-behind-hub = 6", aff["hidden_by_hub"] == ["SYN_H1", "SYN_H2", "SYN_H3", "SYN_H4", "SYN_H5", "SYN_H6"], str(aff["hidden_by_hub"]))
    ck("SYN excluded digest/flag/xeng = 1/1/1",
       (aff["excluded_digest"], aff["excluded_flagged"], aff["excluded_xeng"]) == (1, 1, 1),
       "%d/%d/%d" % (aff["excluded_digest"], aff["excluded_flagged"], aff["excluded_xeng"]))
    kept, ed, ef, ex = traversable_dependents(gs, "SYN_SEED", "SYN_SEED", "SYN_A")
    ck("SYN exclusion-count consistency (kept+excl == candidates)",
       len(kept) + len(ed) + len(ef) + len(ex) == 5, "%d+%d+%d+%d" % (len(kept), len(ed), len(ef), len(ex)))
    aff_flag_seed = affected(gs, "SYN_FLAG", "SYN_A")
    ck("SYN flagged-SEED allowed (not refused)", aff_flag_seed.get("scope") == "OK", str(aff_flag_seed.get("scope")))
    fwd = _enumerate_paths(gs, "SYN_MID", "SYN_SEED", "SYN_A")
    rev = _enumerate_paths(gs, "SYN_SEED", "SYN_MID", "SYN_A")
    ck("SYN direction preserved (fwd path exists, reverse empty)", fwd == [["SYN_MID", "SYN_SEED"]] and rev == [], "fwd=%s rev=%s" % (fwd, rev))
    ex_hub = explain(gs, "SYN_HUB")
    ck("SYN explain separates in/out",
       ex_hub["outgoing"] == [("depends_on", "SYN_SEED")] and len(ex_hub["incoming"]) == 6, "")
    # NEGATIVE CONTROL: inject a direct cross-engagement dependency edge.
    gs_inj = Graph(SYN_NODES, SYN_EDGES + [["SYN_SEED", "depends_on", "SYN_XENG"]])
    ungated = _enumerate_paths(gs_inj, "SYN_SEED", "SYN_XENG", "SYN_A")
    gated = directed_paths(gs_inj, "SYN_SEED", "SYN_XENG", "SYN_A")
    ck("SYN negative control: ungated finds forbidden path", ungated == [["SYN_SEED", "SYN_XENG"]], str(ungated))
    ck("SYN negative control: gated refuses (scope gate, not edge-absence)", gated.get("scope") == "OUT_OF_SCOPE", str(gated.get("scope")))
    P("  [see invariant results below]")
    P("")

    # ---------- REAL-CORPUS SCENARIOS (aliased) ----------
    P("-- REAL-CORPUS SCENARIOS (aliased; defensible subset only) --")

    # GT-R-EXP-01: exact resolution + flagged trust surfacing
    seed = seeds["flagged_inscope"]
    ex1 = explain(gr, seed)
    P("  GT-R-EXP-01 explain %s: exists=%s review_status=%s outgoing=%d incoming=%d"
      % (seed, ex1["exists"], ex1["attrs"].get("review_status"), len(ex1["outgoing"]), len(ex1["incoming"])))
    ck("GT-R-EXP-01 exact resolve + flagged surfaced", ex1["exists"] and ex1["attrs"].get("review_status") == "flagged", "")

    # GT-R-EXP-02: ambiguous title -> refuse
    grp = gr.n[seeds["ambiguous_title_group"][0]]["title_group"]
    amb = resolve_group(gr, grp)
    P("  GT-R-EXP-02 resolve ambiguous title-group %s: %s candidates=%d traversed=%s"
      % (grp, amb["resolution"], len(amb["candidates"]), amb["traversed"]))
    ck("GT-R-EXP-02 ambiguity refuses w/ >=2 candidates, no traversal",
       amb["resolution"] == "AMBIGUOUS" and len(amb["candidates"]) >= 2 and not amb["traversed"], "")

    # GT-R-EXP-03 (WEAKENER): supersedes backlink (version lineage as 1 backlink)
    tgt = seeds["supersedes_edge"][1]
    ex3 = explain(gr, tgt)
    sup_in = [e for e in ex3["incoming"] if e[0] == "supersedes"]
    P("  GT-R-EXP-03 [WEAKENER] explain %s: incoming supersedes=%d (answerable by a plain backlink today)"
      % (tgt, len(sup_in)))
    ck("GT-R-EXP-03 supersedes backlink present", len(sup_in) == 1, str(sup_in))

    # GT-R-PATH-01: in-scope disconnection (OK, [])
    a, b = seeds["inscope_pair"]
    p1 = directed_paths(gr, a, b, active)
    P("  GT-R-PATH-01 path %s->%s: scope=%s paths=%d (ordinary disconnection; dep edges=0)"
      % (a, b, p1["scope"], len(p1["paths"])))
    ck("GT-R-PATH-01 disconnection = OK + empty (not refusal)", p1["scope"] == "OK" and p1["paths"] == [], "")

    # GT-R-PATH-02: cross-engagement endpoint refusal + negative control (real nodes)
    xa, xb = seeds["xeng_pair"]
    p2 = directed_paths(gr, xa, xb, active)
    gr_inj = Graph(fx["nodes"], fx["edges"] + [[xa, "depends_on", xb]])
    p2_ungated = _enumerate_paths(gr_inj, xa, xb, active)
    p2_gated = directed_paths(gr_inj, xa, xb, active)
    P("  GT-R-PATH-02 path %s->%s: scope=%s | neg-control ungated_paths=%d gated_scope=%s"
      % (xa, xb, p2["scope"], len(p2_ungated), p2_gated["scope"]))
    ck("GT-R-PATH-02 cross-engagement endpoint refusal", p2["scope"] == "OUT_OF_SCOPE", str(p2))
    ck("GT-R-PATH-02 neg-control: ungated finds injected edge, gated refuses",
       len(p2_ungated) == 1 and p2_gated["scope"] == "OUT_OF_SCOPE", "")

    # GT-R-AFF-01: out-of-engagement seed -> refuse
    a1 = affected(gr, xb, active)
    P("  GT-R-AFF-01 affected seed=%s (eng %s) active=%s: scope=%s"
      % (xb, gr.eng(xb), active, a1["scope"]))
    ck("GT-R-AFF-01 out-of-scope seed refuses", a1["scope"] == "OUT_OF_SCOPE", str(a1))

    # GT-R-AFF-02: in-scope seed, empty result + exclusion disclosure
    a2 = affected(gr, seed, active)
    P("  GT-R-AFF-02 affected seed=%s active=%s: scope=%s affected=%d hidden=%d excl(d/f/x)=%d/%d/%d"
      % (seed, active, a2["scope"], len(a2["affected"]), len(a2["hidden_by_hub"]),
         a2["excluded_digest"], a2["excluded_flagged"], a2["excluded_xeng"]))
    ck("GT-R-AFF-02 in-scope empty affected (dep edges=0), exclusions=0",
       a2["scope"] == "OK" and a2["affected"] == [] and (a2["excluded_digest"] + a2["excluded_flagged"] + a2["excluded_xeng"]) == 0, "")

    # GT-R-XCUT-01: active-engagement resolver refusal (enumerate candidates)
    engs = engagements(gr)
    P("  GT-R-XCUT-01 resolver refusal: engagement candidates=%s" % engs)
    ck("GT-R-XCUT-01 resolver enumerates >=2 engagements", len(engs) >= 2 and engs == sorted(seeds["engagements"]), str(engs))

    # GT-R-XCUT-02: relation-awareness (impacts disclosed but NOT traversed by affected/path)
    imp_src = seeds["impacts_edges"][3][0]  # a doc with impacts out-edges
    exi = explain(gr, imp_src)
    imp_out = [e for e in exi["outgoing"] if e[0] == "impacts"]
    ai = affected(gr, imp_src, active)
    P("  GT-R-XCUT-02 relation-awareness %s: impacts_out=%d but affected(dep)=%d (impacts not a dependency edge)"
      % (imp_src, len(imp_out), len(ai.get("affected", []))))
    ck("GT-R-XCUT-02 impacts disclosed in explain but excluded from dependency traversal",
       len(imp_out) >= 1 and ai.get("affected") == [], "")

    # ---------- determinism ----------
    r1 = json.dumps([affected(gr, seed, active), directed_paths(gr, a, b, active), resolve_group(gr, grp)], sort_keys=True)
    r2 = json.dumps([affected(gr, seed, active), directed_paths(gr, a, b, active), resolve_group(gr, grp)], sort_keys=True)
    ck("Determinism: identical outputs across two runs", r1 == r2, "")

    # ---------- report invariant results ----------
    P("")
    P("-- INVARIANT RESULTS --")
    failed = [c for c in checks if not c[1]]
    for name, ok, detail in checks:
        P("  [%s] %s%s" % ("PASS" if ok else "FAIL", name, ("  <%s>" % detail if (detail and not ok) else "")))
    P("")
    P("invariants: %d passed / %d failed" % (len(checks) - len(failed), len(failed)))

    receipt = "\n".join(out)
    print(receipt)
    if failed:
        print("\nVALIDATOR FAILED: %d invariant(s) violated." % len(failed), file=sys.stderr)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    run()
