"""Fetch one trial from both registers. Stores reduced, contact-free records only (data/records/<nct>.json.gz)."""
import gzip, json, hashlib, datetime, pathlib, sys
from common import get
from eu_parse import reduce_page

ROOT = pathlib.Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "records"
EU = "https://www.clinicaltrialsregister.eu/ctr-search/trial/{}/results"
FIELDS = "|".join([
    "protocolSection.identificationModule.nctId", "protocolSection.identificationModule.orgStudyIdInfo.id",
    "protocolSection.statusModule", "protocolSection.designModule.enrollmentInfo",
    "resultsSection.adverseEventsModule.frequencyThreshold", "resultsSection.adverseEventsModule.timeFrame",
    "resultsSection.adverseEventsModule.eventGroups", "hasResults"])


def record(nct, eudract):
    path = STORE / f"{nct}.json.gz"
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    s, body = get(EU.format(eudract))
    page = body.decode("utf-8", "replace")
    eu = reduce_page(page) if s == 200 else None
    s2, b2 = get(f"https://clinicaltrials.gov/api/v2/studies/{nct}?fields={FIELDS}")
    ct = json.loads(b2) if s2 == 200 else None
    rec = {"nct": nct, "eudract": eudract, "accessed": datetime.date.today().isoformat(),
           "eu_status": s, "eu_sha256": hashlib.sha256(body).hexdigest(), "eu": eu, "ct": ct}
    STORE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(rec).encode()))
    return rec
