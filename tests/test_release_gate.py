"""LOCAL failure test asked for in the brief: a bad model must be refused by the release gate."""
import json

import pytest
from sklearn.model_selection import train_test_split

import evaluate
import gate
import generate_incidents
import pandas as pd
from train import build_model


@pytest.fixture(scope="module")
def split():
    df = pd.DataFrame(generate_incidents.make_rows(300, 42))
    df["text"] = df["short_description"] + " " + df["description"]
    return train_test_split(df, test_size=0.25, random_state=42, stratify=df["assignment_group"])


def report(name, metrics):
    result = gate.check(metrics)
    print(f"\n{name}: {json.dumps(metrics)}\nGATE: {json.dumps(result)}")
    return result


def test_good_model_passes(split):
    train, test = split
    metrics, _ = evaluate.score(build_model().fit(train["text"], train["assignment_group"]), test)
    assert report("GOOD MODEL", metrics)["passed"]


def test_bad_model_is_rejected(split):
    train, test = split
    shuffled = train["assignment_group"].sample(frac=1, random_state=1).values  # answers mixed up on purpose
    metrics, _ = evaluate.score(build_model().fit(train["text"], shuffled), test)
    result = report("BAD MODEL (trained on shuffled labels)", metrics)
    assert not result["passed"] and len(result["reasons"]) == 2


def test_good_average_but_missed_security_is_rejected():
    result = gate.check({"macro_f1": 0.95, "cyber_recall": 0.80})
    assert not result["passed"] and "cyber_recall" in result["reasons"][0]


def test_exact_threshold_passes():
    assert gate.check({"macro_f1": gate.MIN_MACRO_F1, "cyber_recall": gate.MIN_CYBER_RECALL})["passed"]
