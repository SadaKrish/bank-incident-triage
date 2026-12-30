# Demo plan (maximum 5 minutes; aim for 4:30)

Before recording: open the live address with `/health` to wake the service, and open the browser tabs in order. Never show a page with a key on it.

| Time | Show | Explain in your own words |
|---|---|---|
| 0:00-0:25 | Architecture diagram | The bank problem; what each of the two models does |
| 0:25-1:05 | A green train-pipeline run, then the Releases page | The gate rule and why cyber recall matters; a person approved the version |
| 1:05-1:30 | The refused, then the green deploy-model run | Separate workflow and keys; it refuses unapproved models |
| 1:30-2:15 | "Check the live service" step in deploy-model | 401 without the key, answers with it; the version name proves which model is live |
| 2:15-3:10 | triage-demo, `fraud_with_pii` | What was masked; the note from Gemini |
| 3:10-3:45 | triage-demo, `harmful` | The safety check stopped it before routing or note writing |
| 3:45-4:15 | triage-demo, `model_down` | Routing still works, safe template used |
| 4:15-4:30 | EVIDENCE.md | Where the remaining proof is |
