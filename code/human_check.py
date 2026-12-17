"""Draw the human check sheet after the analysis: up to 30 differing and 10 agreeing trials, seeded."""
import csv, json, random, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def draw(rows, seed=20261217):
    r = random.Random(seed)
    yes = sorted((x for x in rows if x["sae_differs"]), key=lambda x: x["nct"])
    no = sorted((x for x in rows if not x["sae_differs"]), key=lambda x: x["nct"])
    s = r.sample(yes, min(30, len(yes))) + r.sample(no, min(10, len(no)))
    r.shuffle(s)
    return s


def main():
    rows = json.loads((ROOT / "results" / "trials.json").read_text(encoding="utf-8"))
    with open(ROOT / "data" / "frame.csv", encoding="utf-8") as f:
        eu = {x["nct"]: x["eudract"] for x in csv.DictReader(f)}
    with open(ROOT / "results" / "human_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["eu_page", "ctgov_page", "eu_total_sae_read", "ctgov_total_sae_read", "same_total_participants (y/n)", "note"])
        for x in draw(rows):
            w.writerow([f"https://www.clinicaltrialsregister.eu/ctr-search/trial/{eu[x['nct']]}/results",
                        f"https://clinicaltrials.gov/study/{x['nct']}?tab=results", "", "", "", ""])


if __name__ == "__main__":
    main()
