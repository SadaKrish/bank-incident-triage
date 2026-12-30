"""Collect everything the live service needs into one folder: the code and ONE approved model.

  python scripts/build_bundle.py model-v3
Stops with an error if the version is not Approved or its file has changed since the approval.
"""
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "registry"))
import registry  # noqa: E402


def build(repo, version, out):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    registry.fetch_approved(repo, version, out / "live_model")
    for source, name in (("service/main.py", "main.py"), ("ml/inference.py", "inference.py"),
                         ("requirements-serve.txt", "requirements.txt"), (".python-version", ".python-version")):
        shutil.copy(ROOT / source, out / name)


if __name__ == "__main__":
    try:
        build(os.environ["GITHUB_REPOSITORY"], sys.argv[1], ROOT / "bundle")
    except registry.NotDeployable as e:
        sys.exit(f"REFUSED: {sys.argv[1]}: {e}")
    print(f"{sys.argv[1]} is Approved, unchanged and ready to deploy")
