"""Render runs this while it builds the service. It puts the approved model inside the build.

The build fails if the version is not Approved, and Render then keeps the old version live.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "registry"))
import registry  # noqa: E402

version = os.environ.get("MODEL_VERSION", "")
repo = os.environ.get("RENDER_GIT_REPO_SLUG") or os.environ.get("GITHUB_REPOSITORY", "")
if not version:
    print("MODEL_VERSION is not set yet: building without a model. Run the deploy-model workflow.")
else:
    try:
        registry.fetch_approved(repo, version, "live_model")
    except registry.NotDeployable as e:
        sys.exit(f"BUILD REFUSED: {version}: {e}")
    print(f"{version} is in the build")
