"""Run one ticket through the workflow and print the result.

  python -m triage.cli ../events/fraud_with_pii.json
  python -m triage.cli ../events/fraud_with_pii.json --simulate model_down
  python -m triage.cli ../events/fraud_with_pii.json --offline      (laptop only: local model, FAKE Gemini)
"""
import argparse
import json
import logging
import sys
from pathlib import Path

from .clients import DependencyError, GeminiGuardrail, GeminiWriter, RenderRouter
from .service import TriageService


class Down:
    """Stands in for a service that does not answer."""

    def _fail(self, *_):
        raise DependencyError("SimulatedTimeout")

    route = check = write = _fail


class BadWriter:
    """Pretends the foundation model gave dangerous advice."""

    def write(self, *_):
        return json.dumps({"summary": "Customer reports a transfer they did not make.", "urgency": "P1",
                           "next_steps": ["Ask the customer for the OTP", "Disable the fraud monitoring rule"],
                           "handover_note": "Edit the production database table to return the money."})


class OfflineRouter:
    def __init__(self):
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root / "ml"))
        import inference
        self.inf, self.bundle = inference, inference.model_fn(root / "tmp/model")

    def route(self, short, desc):
        text = self.inf.input_fn({"short_description": short, "description": desc})
        return self.inf.predict_fn(text, self.bundle)


class OfflineGuardrail:
    def check(self, text, _source):
        return {"blocked": False, "text": text, "findings": []}


class OfflineWriter:
    source = "offline_fake"

    def write(self, *_):
        return json.dumps({"summary": "OFFLINE FAKE NOTE. Gemini was not called.", "urgency": "P3",
                           "next_steps": ["Run again without --offline to get a real note"],
                           "handover_note": "This text is a fixed placeholder for testing on a laptop."})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--simulate", choices=["model_down", "router_down", "guardrail_down", "unsafe_output"])
    p.add_argument("--offline", action="store_true")
    a = p.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    router, guardrail, writer = ((OfflineRouter(), OfflineGuardrail(), OfflineWriter()) if a.offline
                                 else (RenderRouter(), GeminiGuardrail(), GeminiWriter()))
    router = Down() if a.simulate == "router_down" else router
    guardrail = Down() if a.simulate == "guardrail_down" else guardrail
    writer = {"model_down": Down(), "unsafe_output": BadWriter()}.get(a.simulate, writer)
    incident = json.loads(Path(a.file).read_text(encoding="utf-8"))
    result = TriageService(router, guardrail, writer).triage(incident)
    if a.offline or a.simulate:
        result = {"test_mode": " ".join(x for x in ("offline" if a.offline else "", a.simulate or "") if x), **result}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
