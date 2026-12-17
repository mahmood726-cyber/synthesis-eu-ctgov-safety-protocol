"""Shared, polite HTTP access. Generic client name; no personal details in requests."""
import time, urllib.request, urllib.error

UA = "registry-comparison-research/0.1"
DELAY = {"www.clinicaltrialsregister.eu": 4.0, "clinicaltrials.gov": 1.5}
_last = {}


def get(url, tries=3, timeout=90):
    host = url.split("/")[2]
    for i in range(tries):
        wait = _last.get(host, 0) + DELAY.get(host, 4.0) - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, b""
            if e.code in (403, 429):  # refused or throttled: stop, do not work around
                raise SystemExit(f"STOP: HTTP {e.code} from {host}")
            if i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(20 * (i + 1))
