"""Tell Render to build and release one approved model version, then wait until it is live.

Needs RENDER_API_KEY and RENDER_SERVICE_ID. GITHUB_SHA fixes the code version.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.render.com/v1/services"
FAILED = {"build_failed", "update_failed", "pre_deploy_failed", "canceled", "deactivated"}


def call(method, path, body=None):
    req = urllib.request.Request(f"{API}/{os.environ['RENDER_SERVICE_ID']}{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {os.environ['RENDER_API_KEY']}",
                                          "Accept": "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"{}")


def current_version():
    try:
        return call("GET", "/env-vars/MODEL_VERSION").get("value", "")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ""
        raise


def set_version(version):
    call("PUT", "/env-vars/MODEL_VERSION", {"value": version})


def wait(deploy_id, limit=1200, pause=10):
    status, end = "", time.monotonic() + limit
    while time.monotonic() < end:
        now = call("GET", f"/deploys/{deploy_id}")["status"]
        if now != status:
            status = now
            print("deploy status:", status, flush=True)
        if status == "live" or status in FAILED:
            return status
        time.sleep(pause)
    return "timeout"


def main(version):
    old = current_version()
    print(f"version now: {old or 'none'}  ->  new version: {version}")
    set_version(version)
    try:
        body = {"commitId": os.environ["GITHUB_SHA"]} if os.environ.get("GITHUB_SHA") else {}
        deploy = call("POST", "/deploys", body)
        if not deploy.get("id"):  # Render may answer 202 "queued" without details
            time.sleep(5)
            deploy = call("GET", "/deploys?limit=1")[0]["deploy"]
        status = wait(deploy["id"])
    except Exception:
        set_version(old)
        raise
    if status != "live":
        set_version(old)  # the old build is still live, so the setting must match it
        sys.exit(f"Deployment ended as '{status}'. The previous version stays live.")


if __name__ == "__main__":
    main(sys.argv[1])
