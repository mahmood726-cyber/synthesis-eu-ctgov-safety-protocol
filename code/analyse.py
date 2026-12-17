"""Main analysis. Refuses to run unless the frozen files match PROTOCOL.sha256."""
import hashlib, json, math, pathlib, sys, collections
import linkage
import eu_parse_b
from split import main_order

ROOT = pathlib.Path(__file__).resolve().parents[1]
N_TARGET = 300   # comparable trials
N_MAX = 1200     # trials fetched at most
COMMON, RARE = 0.10, 0.05


def check_frozen():
    for line in (ROOT / "PROTOCOL.sha256").read_text(encoding="utf-8").splitlines():
        h, rel = line.split("  ", 1)
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
            raise SystemExit(f"frozen file changed: {rel}")


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        raise ValueError("no comparable trials")
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def verdict(lo, hi):
    if lo > COMMON:
        return "common"
    if hi < RARE:
        return "rare"
    return "intermediate or uncertain"


def outcomes(rec):
    a, b = linkage.eu_groups(rec), linkage.ct_groups(rec)
    sa, sb = sum(g["sae"] for g in a), sum(g["sae"] for g in b)
    out = {"nct": rec["nct"], "eu_sae": sa, "ct_sae": sb, "sae_differs": sa != sb,
           "pairs_differ": sorted((g["exposed"], g["sae"]) for g in a) != sorted((g["exposed"], g["sae"]) for g in b),
           "same_timeframe_text": linkage.norm_timeframe(rec), "deaths_differs": None}
    if linkage.deaths_available(rec):
        out["eu_deaths"], out["ct_deaths"] = sum(g["deaths"] for g in a), sum(g["deaths"] for g in b)
        out["deaths_differs"] = out["eu_deaths"] != out["ct_deaths"]
    return out


def second_parser_agrees(rec):
    """Independent parser B on the same stored section: group-level SAE and denominators must match parser A."""
    b = eu_parse_b.parse_ae(rec["eu"]["ae_html"])
    if not b or b["sae"] is None:
        return False
    a = linkage.eu_groups(rec)
    pairs = [(e, k) for k, e in zip(b["sae"], b["exposed"]) if e or k]
    mine = [(g["exposed"], g["sae"]) for g in a]
    return all(pairs.count(x) >= mine.count(x) for x in mine)


def estimate(flags):
    k, n = sum(flags), len(flags)
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": k / n, "lo": lo, "hi": hi}


def main():
    check_frozen()
    from fetch import record
    flows, rows = collections.Counter(), []
    for i, (nct, e) in enumerate(main_order()[:N_MAX]):
        rec = record(nct, e)
        f = linkage.flow(rec)
        flows[f] += 1
        if f == "comparable":
            rows.append(dict(outcomes(rec), parser_b_agrees=second_parser_agrees(rec)))
        if len(rows) == N_TARGET:
            break
    res = {"fetched": sum(flows.values()), "flow": dict(sorted(flows.items())),
           "primary_sae": estimate([r["sae_differs"] for r in rows])}
    res["parser_disagreements"] = [r["nct"] for r in rows if not r["parser_b_agrees"]]
    res["primary_verdict"] = verdict(res["primary_sae"]["lo"], res["primary_sae"]["hi"])
    d = [r for r in rows if r["deaths_differs"] is not None]
    if d:
        res["deaths"] = estimate([r["deaths_differs"] for r in d])
        res["either"] = estimate([r["sae_differs"] or r["deaths_differs"] for r in d])
    res["pairs"] = estimate([r["pairs_differ"] for r in rows])
    for name, val in (("same_timeframe_text", True), ("other_timeframe_text", False)):
        s = [r["sae_differs"] for r in rows if r["same_timeframe_text"] is val]
        if s:
            res[name] = estimate(s)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (out / "trials.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
