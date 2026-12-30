"""Check the live service: the right version answers, a call without the key is refused, golden tickets are correct.

  python scripts/smoke_test.py model-v3        (needs ROUTER_URL and ROUTER_API_KEY)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = os.environ["ROUTER_URL"].rstrip("/")


def request(path, body=None, key=None):
    headers = {"Content-Type": "application/json", **({"X-API-Key": key} if key else {})}
    req = urllib.request.Request(URL + path, headers=headers, data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (OSError, ValueError):
        return 0, {}


def main(version):
    release = None
    for _ in range(12):  # the service may be waking up or changing over
        release = request("/health")[1].get("release")
        if release == version:
            break
        time.sleep(10)
    checks = [(f"live version is {version}", release == version)]
    golden = json.loads((Path(__file__).resolve().parents[1] / "events/golden.json").read_text(encoding="utf-8"))
    body = {k: golden[0][k] for k in ("short_description", "description")}
    for name, key in (("without a key", None), ("with a wrong key", "wrong")):
        code, _ = request("/predict", body, key)
        checks.append((f"call {name} is refused (HTTP {code})", code == 401))
    for t in golden:
        code, r = request("/predict", {k: t[k] for k in ("short_description", "description")}, os.environ["ROUTER_API_KEY"])
        checks.append((f"{t['expected']}: HTTP {code}, answered {r.get('team')} from {r.get('release')}",
                       r.get("team") == t["expected"] and r.get("release") == version))
    for name, ok in checks:
        print("PASS" if ok else "FAIL", name)
    sys.exit(0 if all(ok for _, ok in checks) else 1)


if __name__ == "__main__":
    main(sys.argv[1])
