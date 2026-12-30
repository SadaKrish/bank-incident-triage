"""Pipeline step 2: train the incident router (TF-IDF + logistic regression)."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def build_model():
    # Digits are ignored: account and card numbers must not influence the routing.
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, stop_words="english",
                                  token_pattern=r"(?u)\b[^\W\d_]{2,}\b")),
        ("clf", LogisticRegression(alpha=0.1, max_iter=1000, class_weight="balanced")),
    ])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--train", default="tmp/prep/train")
    p.add_argument("--model-dir", default="tmp/model")
    p.add_argument("--release", default="local")
    a = p.parse_args()
    df = pd.read_csv(Path(a.train) / "train.csv")
    model = build_model().fit(df["text"], df["assignment_group"])
    out = Path(a.model_dir)
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out / "model.joblib")
    (out / "metadata.json").write_text(json.dumps({"release": a.release, "train_rows": len(df),
                                                    "scikit_learn": sklearn.__version__}))
    print(f"trained release {a.release} on {len(df)} rows")


if __name__ == "__main__":
    main()
