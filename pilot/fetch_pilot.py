"""Fetch pilot-pool ranks [a, b). python fetch_pilot.py 0 60"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "code"))
from split import pilot_pool
from fetch import record

for nct, e in pilot_pool()[int(sys.argv[1]):int(sys.argv[2])]:
    r = record(nct, e)
    print(nct, e, r["eu_status"], bool(r["eu"] and r["eu"]["ae_html"]), flush=True)
