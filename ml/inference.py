"""Serving code: the web service (service/main.py) calls these functions for every request.

Request:  {"short_description": "...", "description": "..."}
Response: {"team": "...", "confidence": 0.93, "top3": [...], "release": "rc-..."}
"""
import json
from pathlib import Path

import joblib


def model_fn(model_dir):
    d = Path(model_dir)
    return {"model": joblib.load(d / "model.joblib"), "release": json.loads((d / "metadata.json").read_text())["release"]}


def input_fn(data):
    text = f"{data.get('short_description', '')} {data.get('description', '')}".strip()
    if not text:
        raise ValueError("short_description or description is required")
    return text


def predict_fn(text, bundle):
    model = bundle["model"]
    ranked = sorted(zip(model.classes_, model.predict_proba([text])[0]), key=lambda x: -x[1])
    top3 = [{"team": str(t), "confidence": round(float(c), 4)} for t, c in ranked[:3]]
    return {**top3[0], "top3": top3, "release": bundle["release"]}
