"""Sampling frame: ClinicalTrials.gov studies with posted results and exactly one well-formed EudraCT number.
Writes data/frame.csv (nct,eudract). Requests identification fields only."""
import csv, json, re, sys, datetime, pathlib, urllib.parse
from common import get

ROOT = pathlib.Path(__file__).resolve().parents[1]
EUDRACT = re.compile(r"^(?:EUDRACT[\s:#-]*)?((?:19|20)\d{2}-\d{6}-\d{2})$", re.I)


def eudract_numbers(idm):
    ids = [idm.get("orgStudyIdInfo", {})] + idm.get("secondaryIdInfos", [])
    out = set()
    for d in ids:
        m = EUDRACT.match((d.get("id") or "").strip())
        if m:
            out.add(m.group(1))
    return out


def main():
    base = "https://clinicaltrials.gov/api/v2/studies"
    params = {"aggFilters": "results:with", "pageSize": "1000",
              "fields": "protocolSection.identificationModule.nctId|protocolSection.identificationModule.orgStudyIdInfo.id|protocolSection.identificationModule.secondaryIdInfos.id"}
    token, rows, total = None, [], 0
    while True:
        p = dict(params, **({"pageToken": token} if token else {}))
        status, body = get(base + "?" + urllib.parse.urlencode(p))
        d = json.loads(body)
        for s in d["studies"]:
            total += 1
            idm = s["protocolSection"]["identificationModule"]
            e = eudract_numbers(idm)
            if len(e) == 1:
                rows.append((idm["nctId"], e.pop()))
        token = d.get("nextPageToken")
        if not token:
            break
    rows.sort()
    with open(ROOT / "data" / "frame.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nct", "eudract"])
        w.writerows(rows)
    print("with results", total, "frame", len(rows), "distinct eudract", len({r[1] for r in rows}),
          "accessed", datetime.date.today())


if __name__ == "__main__":
    main()
