# Evidence

Screenshots are in `docs/evidence/`. No keys are shown. Demo video: **TODO link**

| Criterion (marks) | Evidence |
|---|---|
| A1 Automated pipeline (10) | [a1-pipeline.png](evidence/a1-pipeline.png), [train-pipeline run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52774069611) |
| A2 Gate and failure test (10) | `evidence/a2-local-gate.png` (local test), [test code](../tests/test_release_gate.py), [rejected cloud run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52774434196) |
| A3 Registry, versions, approval (10) | [a3-registry.png](evidence/a3-registry.png), [model-v1](https://github.com/SadaKrish/bank-incident-triage/releases/tag/model-v1), [approval run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52783475988) |
| A4 Separate CI/CD (10) | [refused before approval](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52780304042), [successful deployment](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52784432752) |
| A5 Authenticated inference (7) | [a5-live-check.png](evidence/a5-live-check.png) ([last step of this run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52784432752)) |
| A6 Rollback (3) | [Decision note](DECISION_NOTE.md), section Rollback |
| B1 Foundation model (10) | [b1-payment.png](evidence/b1-payment.png), [scenario run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52786284251) |
| B2 Output validation (8) | [b2-unsafe-output.png](evidence/b2-unsafe-output.png), [scenario run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52786284251), [validation.py](../app/triage/validation.py) |
| B3 Sensitive data (8) | [b3-masking.png](evidence/b3-masking.png), [scenario run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52786284251), [pii.py](../app/triage/pii.py) |
| B4 Safety and guardrails (8) | [b4-harmful.png](evidence/b4-harmful.png), [scenario run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52786284251), [clients.py](../app/triage/clients.py) |
| B5 Dependency failure (6) | [b5-model-down.png](evidence/b5-model-down.png), [b5-router-down.png](evidence/b5-router-down.png), [scenario run](https://github.com/SadaKrish/bank-incident-triage/actions/runs/52786284251) |
| C Documentation (10) | [Diagram](architecture.png), [README](../README.md), video |
