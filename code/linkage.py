"""Eligibility and comparability rules. Nothing here looks at whether SAE or death numerators agree."""
import re, datetime
from eu_parse import parse_ae

TOTAL = re.compile(r"^(total|overall|all (treated )?(subjects|participants|patients))\b", re.I)
MONTHS = 31  # tolerance in days between the two study completion dates


def drop_empty(groups):
    """Remove reporting groups with nobody exposed and no events (e.g. an empty follow-up period)."""
    return [g for g in groups if g["exposed"] or g["sae"] or g.get("deaths")]


def drop_total(groups):
    """Remove one aggregate column: 3+ groups and (denominator = sum of the others, or a 'Total' title)."""
    if len(groups) >= 3:
        s = sum(g["exposed"] for g in groups)
        hits = [i for i, g in enumerate(groups) if 2 * g["exposed"] == s]
        if not hits:
            hits = [i for i, g in enumerate(groups) if TOTAL.match(g["title"])]
        if hits:
            return groups[: hits[-1]] + groups[hits[-1] + 1:]
    return groups


def eu_groups(rec):
    eu = rec.get("eu")
    if not eu or not eu["ae_html"]:
        return None
    a = parse_ae(eu["ae_html"])
    if not a or not all(g["sae"] is not None and g["exposed"] is not None for g in a["groups"]):
        return None
    return drop_total(drop_empty(a["groups"]))


def ct_groups(rec):
    ae = ((rec.get("ct") or {}).get("resultsSection") or {}).get("adverseEventsModule") or {}
    gs = ae.get("eventGroups") or []
    if not gs or not all("seriousNumAffected" in g and "seriousNumAtRisk" in g for g in gs):
        return None
    return drop_total(drop_empty([{"title": g.get("title", ""), "sae": g["seriousNumAffected"], "exposed": g["seriousNumAtRisk"],
                        "deaths": g.get("deathsNumAffected"), "deaths_at_risk": g.get("deathsNumAtRisk")} for g in gs]))


def parse_date(s):
    for f in ("%Y-%m-%d", "%d %b %Y", "%Y-%m"):
        try:
            d = datetime.datetime.strptime(s.strip(), f).date()
            return d, f
        except (ValueError, AttributeError):
            pass
    return None, None


def same_completion(rec):
    eu_d, _ = parse_date(rec["eu"]["info"].get("Global end of trial date", ""))
    c = (rec["ct"]["protocolSection"]["statusModule"].get("completionDateStruct") or {}).get("date", "")
    ct_d, f = parse_date(c)
    if not eu_d or not ct_d:
        return None
    if f == "%Y-%m":  # month precision
        ct_d = ct_d.replace(day=15)
    return abs((eu_d - ct_d).days) <= MONTHS


def flow(rec):
    """Ordered exclusion reasons; returns the first that applies, or 'comparable'."""
    eu = rec.get("eu")
    if not eu or not eu["has_results"]:
        return "01 no EU results page"
    if eu_groups(rec) is None:
        return "02 no tabular EU safety data"
    if ct_groups(rec) is None:
        return "03 no tabular ClinicalTrials.gov safety data"
    if eu["flag_placeholder"]:
        return "04 EU placeholder-data notice"
    other = eu["info"].get("US NCT number", "")
    if re.search(r"NCT\d{8}", other) and rec["nct"] not in other:
        return "05 EU page names a different NCT number"
    info = eu["info"]
    status = rec["ct"]["protocolSection"]["statusModule"].get("overallStatus")
    if info.get("Analysis stage") != "Final" or status not in ("COMPLETED", "TERMINATED"):
        return "06 not a final analysis on both"
    if same_completion(rec) is not True:
        return "07 completion dates differ or missing"
    a, b = eu_groups(rec), ct_groups(rec)
    if len(a) != len(b):
        return "08 different number of reporting groups"
    if sorted(g["exposed"] for g in a) != sorted(g["exposed"] for g in b):
        return "09 different group denominators"
    return "comparable"


def deaths_available(rec):
    a, b = eu_groups(rec), ct_groups(rec)
    return (all(g["deaths"] is not None for g in a) and all(g["deaths"] is not None for g in b)
            and sorted(g["deaths_at_risk"] or -1 for g in b) == sorted(g["exposed"] for g in b))


def norm_timeframe(rec):
    ae = rec["ct"]["resultsSection"]["adverseEventsModule"]
    n = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    return n(parse_ae(rec["eu"]["ae_html"])["timeframe"]) == n(ae.get("timeFrame"))
