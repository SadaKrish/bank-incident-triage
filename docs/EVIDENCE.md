# Evidence

Save screenshots in `docs/evidence/` with these names, then add your run links. Hide every key. Demo video: **TODO link**

| Criterion (marks) | Evidence |
|---|---|
| A1 Automated pipeline (10) | `evidence/a1-pipeline.png`, train-pipeline run: TODO |
| A2 Gate and failure test (10) | `evidence/a2-local-gate.png` (local test), [test code](../tests/test_release_gate.py), rejected cloud run: TODO |
| A3 Registry, versions, approval (10) | `evidence/a3-registry.png`, approve-model run: TODO |
| A4 Separate CI/CD (10) | refused deploy-model run: TODO, successful run: TODO |
| A5 Authenticated inference (7) | `evidence/a5-live-check.png` (last step of deploy-model) |
| A6 Rollback (3) | [Decision note](DECISION_NOTE.md), section Rollback |
| B1 Foundation model (10) | `evidence/b1-payment.png` |
| B2 Output validation (8) | `evidence/b2-unsafe-output.png`, [validation.py](../app/triage/validation.py) |
| B3 Sensitive data (8) | `evidence/b3-masking.png`, [pii.py](../app/triage/pii.py) |
| B4 Safety and guardrails (8) | `evidence/b4-harmful.png`, [clients.py](../app/triage/clients.py) |
| B5 Dependency failure (6) | `evidence/b5-model-down.png`, `evidence/b5-router-down.png` |
| C Documentation (10) | [Diagram](architecture.png), [README](../README.md), video |
