import importlib
import json
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

import deploy_render
import main as service
import registry
import train as train_script

ROOT = Path(__file__).resolve().parents[1]
WF = {p.stem: p.read_text() for p in (ROOT / ".github/workflows").glob("*.yml")}
TICKET = {"description": "fraud transfer"}


def test_only_an_approved_and_unchanged_model_can_be_deployed():
    registry.verify(registry.approval_record(registry.APPROVED, b"model", by="reviewer"), b"model")
    for status in (registry.PENDING, registry.REJECTED):
        with pytest.raises(registry.NotDeployable, match=status):
            registry.verify(registry.approval_record(status, b"model"), b"model")
    with pytest.raises(registry.NotDeployable, match="not the file"):
        registry.verify(registry.approval_record(registry.APPROVED, b"model"), b"another model")


def test_strange_version_names_are_refused():
    with pytest.raises(registry.NotDeployable):
        registry.download("a/b", "../../x", "model.joblib")


def test_pending_version_is_never_written_to_the_build(tmp_path, monkeypatch):
    files = {"model.joblib": b"m", "metadata.json": b"{}",
             "approval.json": json.dumps(registry.approval_record(registry.PENDING, b"m")).encode()}
    monkeypatch.setattr(registry, "download", lambda repo, version, name: files[name])
    with pytest.raises(registry.NotDeployable):
        registry.fetch_approved("a/b", "model-v1", tmp_path / "live")
    assert not (tmp_path / "live").exists()


@pytest.fixture
def live(tmp_path, monkeypatch):
    (tmp_path / "train").mkdir()
    rows = [("cash machine broken", "CARDS-ATM"), ("fraud transfer", "CYBER-SECURITY")] * 5
    (tmp_path / "train/train.csv").write_text("text,assignment_group\n" + "\n".join(f"{a},{b}" for a, b in rows))
    monkeypatch.setattr("sys.argv", ["train.py", "--train", str(tmp_path / "train"), "--model-dir",
                                     str(tmp_path / "model"), "--release", "model-v9"])
    train_script.main()
    monkeypatch.setenv("MODEL_DIR", str(tmp_path / "model"))
    monkeypatch.setenv("ROUTER_API_KEY", "right")
    return TestClient(importlib.reload(service).app)


def test_prediction_needs_the_key(live):
    assert live.post("/predict", json=TICKET).status_code == 401
    assert live.post("/predict", json=TICKET, headers={"X-API-Key": "wrong"}).status_code == 401
    r = live.post("/predict", json=TICKET, headers={"X-API-Key": "right"})
    assert r.status_code == 200 and (r.json()["team"], r.json()["release"]) == ("CYBER-SECURITY", "model-v9")
    assert live.get("/health").json()["release"] == "model-v9"


def test_empty_ticket_is_refused(live):
    assert live.post("/predict", json={}, headers={"X-API-Key": "right"}).status_code == 422


def test_service_without_a_key_stays_closed(live, monkeypatch):
    monkeypatch.delenv("ROUTER_API_KEY")
    assert live.post("/predict", json=TICKET, headers={"X-API-Key": ""}).status_code == 503


@pytest.mark.parametrize("end,setting", [("live", "model-v2"), ("build_failed", "model-v1")])
def test_failed_deployment_puts_the_old_version_back(monkeypatch, end, setting):
    state = {"value": "model-v1"}

    def call(method, path, body=None):
        if method == "PUT":
            state.update(body)
        return {"id": "dep-1", "status": end, **state}

    monkeypatch.setattr(deploy_render, "call", call)
    if end == "live":
        deploy_render.main("model-v2")
    else:
        with pytest.raises(SystemExit, match="previous version stays live"):
            deploy_render.main("model-v2")
    assert state["value"] == setting


def test_build_and_release_are_separate():
    assert "secrets." not in WF["train-pipeline"] and "RENDER" not in WF["train-pipeline"]
    deploy = WF["deploy-model"]
    assert yaml.safe_load(deploy)["jobs"]["deploy"]["environment"] == "production"
    assert deploy.index("registry.py check") < deploy.index("deploy_render.py") < deploy.index("smoke_test.py")
    assert yaml.safe_load((ROOT / "render.yaml").read_text())["services"][0]["autoDeployTrigger"] == "off"


def test_only_models_that_pass_the_gate_are_registered_and_they_wait():
    jobs = yaml.safe_load(WF["train-pipeline"])["jobs"]
    assert jobs["register"]["if"] == "needs.evaluate.outputs.passed == 'true'"
    assert "--status PendingApproval" in WF["train-pipeline"] and "--status Approved" not in WF["train-pipeline"]
    assert yaml.safe_load(WF["approve-model"])["jobs"]["decide"]["environment"] == "model-approval"


def test_no_secrets_in_the_repository():
    pattern = re.compile(r"AIza[\w-]{35}|rnd_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36}|(?:AKIA|ASIA)[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY")
    skip = {".git", ".venv", "tmp", "live_model", "__pycache__", ".pytest_cache"}
    for f in ROOT.rglob("*"):
        if f.is_file() and not skip & set(f.relative_to(ROOT).parts) and f.suffix not in {".png", ".pyc"}:
            assert not pattern.search(f.read_text(encoding="utf-8", errors="ignore")), f
