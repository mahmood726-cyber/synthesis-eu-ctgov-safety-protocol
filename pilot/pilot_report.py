"""Linkage and parser checks on pilot-pool ranks [a, b). Deliberately never compares SAE or death numerators."""
import sys, pathlib, collections, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "code"))
import linkage, eu_parse, eu_parse_b
from split import pilot_pool
from fetch import record

a, b = int(sys.argv[1]), int(sys.argv[2])
c = collections.Counter()
flows = collections.Counter()
for nct, e in pilot_pool()[a:b]:
    r = record(nct, e)
    flows[linkage.flow(r)] += 1
    eu = r["eu"]
    if not eu or not eu["has_results"]:
        continue
    c["eu_results_page"] += 1
    other = eu["info"].get("US NCT number", "")
    c["nct_" + ("same" if nct in other else "different" if re.search(r"NCT\d{8}", other) else "absent")] += 1
    c["final" if eu["info"].get("Analysis stage") == "Final" else "not_final_or_blank"] += 1
    c["placeholder_notice"] += eu["flag_placeholder"]
    g, h = linkage.eu_groups(r), linkage.ct_groups(r)
    pa = eu_parse.parse_ae(eu["ae_html"]) if eu["ae_html"] else None
    pb = eu_parse_b.parse_ae(eu["ae_html"]) if eu["ae_html"] else None
    c["ae_section"] += bool(eu["ae_html"])
    c["A_parsed"] += pa is not None
    c["B_parsed"] += pb is not None
    if pa and pb:
        gs = pa["groups"]
        for key in ("sae", "exposed", "deaths", "deaths_ae"):
            va = [x[key] for x in gs]
            va = None if any(v is None for v in va) else va
            c[f"cells_{key}_compared"] += len(gs)
            c[f"trials_{key}_disagree"] += va != pb[key]
            if va != pb[key]:
                print("  parser disagreement", nct, key, "A-none" if va is None else "A", "B-none" if pb[key] is None else "B")
    if g and h:
        c["both_tabular"] += 1
        c["same_group_count"] += len(g) == len(h)
        c["same_total_exposed"] += sum(x["exposed"] for x in g) == sum(x["exposed"] for x in h)
        c["same_denominators"] += sorted(x["exposed"] for x in g) == sorted(x["exposed"] for x in h)
        c["same_completion_date"] += linkage.same_completion(r) is True
        c["both_have_deaths"] += all(x["deaths"] is not None for x in g + h)
print("ranks", a, b)
for k in sorted(c):
    print(f"  {k}: {c[k]}")
print("flow", dict(sorted(flows.items())))
