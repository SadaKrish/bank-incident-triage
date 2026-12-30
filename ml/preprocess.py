"""Pipeline step 1: check the ticket file and split it into train and test sets."""
import argparse
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

REQUIRED = ["incident_id", "short_description", "description", "assignment_group"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="data/incidents.csv")
    p.add_argument("--output-dir", default="tmp/prep")
    a = p.parse_args()
    df = pd.read_csv(a.input)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    df = df.dropna(subset=REQUIRED).drop_duplicates("incident_id")
    df["text"] = df["short_description"] + " " + df["description"]
    train, test = train_test_split(df, test_size=0.25, random_state=42, stratify=df["assignment_group"])
    for name, part in (("train", train), ("test", test)):
        out = Path(a.output_dir) / name
        out.mkdir(parents=True, exist_ok=True)
        part[["text", "assignment_group"]].to_csv(out / f"{name}.csv", index=False)
        print(f"{name}: {len(part)} rows")


if __name__ == "__main__":
    main()
