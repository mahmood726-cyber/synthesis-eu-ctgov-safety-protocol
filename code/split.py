"""Deterministic split of the frame. Ranks 1-150 in hash order are the pilot pool and never enter the main sample."""
import csv, hashlib, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = "T5-2026-12-17"
N_PILOT_POOL = 150


def ordered(rows):
    """rows: list of (nct, eudract). One-to-one pairs only, in seeded hash order."""
    n = collections.Counter(e for _, e in rows)
    one = [(a, e) for a, e in rows if n[e] == 1]
    return sorted(one, key=lambda r: hashlib.sha256(f"{SEED}|{r[0]}".encode()).hexdigest())


def load():
    with open(ROOT / "data" / "frame.csv", encoding="utf-8") as f:
        return ordered([(r["nct"], r["eudract"]) for r in csv.DictReader(f)])


def pilot_pool():
    return load()[:N_PILOT_POOL]


def main_order():
    return load()[N_PILOT_POOL:]


if __name__ == "__main__":
    print("one-to-one", len(load()), "pilot pool", len(pilot_pool()), "main order", len(main_order()))
