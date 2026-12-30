# Bank incident triage

A prototype for a bank's IT service desk. A custom ML model sends each IT ticket to the right team, and a managed foundation model writes the handover note. MSc in Data Science and AI, University of Moratuwa: Continuous Assessment in Applied AI Deployment.

**Demo video:** TODO link | [Proposal](docs/PROPOSAL.md) | [Decision note](docs/DECISION_NOTE.md) | [Evidence](docs/EVIDENCE.md)

![Architecture](docs/architecture.png)

All data is **synthetic**. Every name, NIC, phone, account and card number is invented.

## Platform

| Need | Service |
|---|---|
| ML pipeline, release gate, approval, deployment | GitHub Actions |
| Model registry | GitHub Releases, with an approval record for each version |
| Live model with a secret key | Render (free web service) |
| Foundation model and safety check | Google Gemini API (two models) |

## What is in this repository

| Folder | Purpose |
|---|---|
| `data/` | Generator and the 1,800 synthetic tickets |
| `ml/` | Preprocess, train, evaluate, release gate, prediction code |
| `registry/` | Model versions, approval record and the check before deployment |
| `service/`, `render.yaml` | The live model as a web service, and its Render configuration |
| `app/triage/` | Masking, safety check, routing, note writing, validation, fallbacks |
| `.github/workflows/` | `ci`, `train-pipeline`, `approve-model`, `deploy-model`, `triage-demo` |
| `scripts/` | Deployment, smoke test, scenarios |
| `tests/` | Automated tests, including the local release-gate failure test |

## Run on a laptop (no cloud)

Python 3.12 or 3.13. On Windows use `py -m venv .venv` and `.venv\Scripts\activate`.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
pytest -s tests/test_release_gate.py      # shows a bad model being rejected

python ml/preprocess.py && python ml/train.py && python ml/evaluate.py
cd app && python -m triage.cli ../events/fraud_with_pii.json --offline
```

`--offline` uses the local ML model and a clearly labelled fake note. It does not call Gemini.

## Set up the cloud parts (once)

The repository must be **public**: on the free GitHub plan, required reviewers only work in public repositories, and Render downloads the model from its release page.

1. **Render:** New > Blueprint > choose this repository > Apply. The first build has no model, which is expected. Copy the service address and the service ID (`srv-...`, in the page address). In Environment, copy `ROUTER_API_KEY`. In Account Settings, create an API key.
2. **GitHub:** Settings > Environments. Create three environments:

| Environment | Protection | Secrets | Variables |
|---|---|---|---|
| `model-approval` | Required reviewer: you | none | none |
| `production` | none needed | `RENDER_API_KEY`, `ROUTER_API_KEY` | `ROUTER_URL`, `RENDER_SERVICE_ID` |
| `triage-app` | none needed | `ROUTER_API_KEY`, `GEMINI_API_KEY` | `ROUTER_URL` |

Keys go only into GitHub and Render secrets. They are never written in a file here.

## Run it

In the Actions tab, choose a workflow and press **Run workflow**.

1. **train-pipeline:** trains and tests a model. If it passes the gate, it is registered as `model-vN` with status *PendingApproval*. Run it once more with `0.99` to see a model being rejected.
2. **deploy-model** with that version: refused, because nobody has approved it yet.
3. **approve-model:** choose the version and *Approved*. GitHub waits until the reviewer confirms.
4. **deploy-model** again: builds, releases and checks the live service.
5. **triage-demo** with `all`: runs every scenario against the live model and Gemini.

**Rollback:** run **deploy-model** with an older Approved version. Show the versions with `python registry/registry.py list --repo OWNER/bank-incident-triage`.

**Clean up:** delete the Render service, the Render API key and the Gemini API key.

## Reused work and own contributions

**Reused or adapted** from the workshop by Ravindu Nirmal Fernando (28 November 2026), repositories: TODO link 1, TODO link 2
- The overall pattern: train, evaluate, conditional gate, register as pending, a person approves, a separate GitHub Actions deployment, and a safety check around both models. The workshop used AWS; this version uses GitHub, Render and Gemini instead.

**AI assistance:** the initial code and documents were drafted with Claude (Anthropic).

**My contributions:** TODO. List only what you did yourself, for example: chose the use case and platform, reviewed and changed [what], set up and tested the cloud services, fixed [which problems], recorded the evidence.
