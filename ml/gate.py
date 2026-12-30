"""Release gate: the rule a model must pass before it can be registered.

The train-pipeline workflow (through ml/evaluate.py) and the local test
(tests/test_release_gate.py) both use this one function.
"""
MIN_MACRO_F1 = 0.85      # every team counts equally, not only the busy ones
MIN_CYBER_RECALL = 0.90  # a missed security incident is the most expensive mistake


def check(metrics: dict, min_macro_f1: float = MIN_MACRO_F1, min_cyber_recall: float = MIN_CYBER_RECALL) -> dict:
    reasons = []
    if metrics["macro_f1"] < min_macro_f1:
        reasons.append(f"macro_f1 {metrics['macro_f1']:.3f} < {min_macro_f1}")
    if metrics["cyber_recall"] < min_cyber_recall:
        reasons.append(f"cyber_recall {metrics['cyber_recall']:.3f} < {min_cyber_recall}")
    return {"passed": not reasons, "reasons": reasons}
