"""Pipeline step 3: score the model on the held-out test set and write evaluation.json."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import f1_score, recall_score

import gate

CRITICAL = "CYBER-SECURITY"


def score(model, test):
    y, pred = test["assignment_group"], model.predict(test["text"])
    labels = sorted(y.unique())
    recalls = recall_score(y, pred, labels=labels, average=None, zero_division=0)
    per_team = {k: round(float(v), 4) for k, v in zip(labels, recalls)}
    return {"macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4),
            "cyber_recall": per_team[CRITICAL]}, per_team


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="tmp/model")
    p.add_argument("--test", default="tmp/prep/test")
    p.add_argument("--output-dir", default="tmp/eval")
    p.add_argument("--min-macro-f1", type=float, default=gate.MIN_MACRO_F1)
    a = p.parse_args()
    test = pd.read_csv(Path(a.test) / "test.csv")
    metrics, per_team = score(joblib.load(Path(a.model) / "model.joblib"), test)
    report = {"metrics": metrics, "recall_per_team": per_team, "test_rows": len(test), "gate": gate.check(metrics, a.min_macro_f1)}
    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "evaluation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
