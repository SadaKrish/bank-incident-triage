"""Model registry built on GitHub Releases.

One release = one model version (model-v1, model-v2, ...). Each has four files:
  model.joblib, metadata.json, evaluation.json and approval.json.
approval.json holds the status (PendingApproval, Approved or Rejected) and the SHA-256 of the
model file, so an approval belongs to one exact file and not only to a name.

  python registry/registry.py list
  python registry/registry.py check model-v3        exit code 1 unless Approved
"""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PENDING, APPROVED, REJECTED = "PendingApproval", "Approved", "Rejected"


class NotDeployable(Exception):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def approval_record(status, model_bytes, by="", run_url="", comment=""):
    if status not in (PENDING, APPROVED, REJECTED):
        raise ValueError(f"unknown status: {status}")
    return {"status": status, "model_sha256": sha256(model_bytes), "decided_by": by, "run": run_url,
            "comment": comment, "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def verify(approval: dict, model_bytes: bytes):
    if approval.get("status") != APPROVED:
        raise NotDeployable(f"status is {approval.get('status')}, not {APPROVED}")
    if approval.get("model_sha256") != sha256(model_bytes):
        raise NotDeployable("the model file is not the file that was approved")


def _get(url):
    headers = {"User-Agent": "bank-incident-triage"}
    if url.startswith("https://api.github.com/") and os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read()


def download(repo, version, name):
    if not re.fullmatch(r"model-v\d+", version):
        raise NotDeployable(f"'{version}' is not a model version such as model-v3")
    try:
        return _get(f"https://github.com/{repo}/releases/download/{version}/{name}")
    except urllib.error.HTTPError as e:
        raise NotDeployable(f"{version}/{name}: HTTP {e.code}") from e


def fetch_approved(repo, version, target):
    """Download a version, but only if it is Approved and unchanged since the approval."""
    approval = json.loads(download(repo, version, "approval.json"))
    model = download(repo, version, "model.joblib")
    verify(approval, model)
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    (target / "model.joblib").write_bytes(model)
    (target / "metadata.json").write_bytes(download(repo, version, "metadata.json"))
    return approval


def versions(repo):
    releases = json.loads(_get(f"https://api.github.com/repos/{repo}/releases?per_page=100"))
    for tag in (r["tag_name"] for r in releases if r["tag_name"].startswith("model-v")):
        approval = json.loads(download(repo, tag, "approval.json"))
        metrics = json.loads(download(repo, tag, "evaluation.json"))["metrics"]
        yield tag, approval, metrics


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["list", "check"])
    p.add_argument("version", nargs="?", default="")
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    a = p.parse_args()
    if not a.repo:
        sys.exit("Add --repo your-name/bank-incident-triage")
    if a.command == "list":
        print(f"{'VERSION':<12}{'STATUS':<18}{'MACRO-F1':<10}{'CYBER RECALL':<14}DECIDED BY")
        for tag, ap, m in versions(a.repo):
            print(f"{tag:<12}{ap['status']:<18}{m['macro_f1']:<10}{m['cyber_recall']:<14}{ap['decided_by'] or '-'}")
        return
    try:
        verify(json.loads(download(a.repo, a.version, "approval.json")), download(a.repo, a.version, "model.joblib"))
    except NotDeployable as e:
        sys.exit(f"REFUSED: {a.version}: {e}")
    print(f"OK: {a.version} is Approved and unchanged since the approval")


if __name__ == "__main__":
    main()
