"""The live model as a small web service on Vercel. Every prediction needs the secret key."""
import hmac
import os
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "ml")]  # in the bundle, or in the repository
import inference  # noqa: E402

app = FastAPI(title="Bank incident router", docs_url=None, redoc_url=None, openapi_url=None)
MODEL_DIR = Path(os.environ.get("MODEL_DIR", HERE / "live_model"))
bundle = inference.model_fn(MODEL_DIR) if (MODEL_DIR / "model.joblib").exists() else None


class Ticket(BaseModel):
    short_description: str = Field(default="", max_length=500)
    description: str = Field(default="", max_length=5000)


def require_key(x_api_key: str = Header(default="")):
    expected = os.environ.get("ROUTER_API_KEY", "")
    if not expected:  # never run open by mistake
        raise HTTPException(503, "the service has no key configured")
    if not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "missing or wrong key")


@app.get("/health")
def health():
    return {"status": "ok", "release": bundle["release"] if bundle else None}


@app.post("/predict", dependencies=[Depends(require_key)])
def predict(ticket: Ticket):
    if bundle is None:
        raise HTTPException(503, "no model is deployed yet")
    try:
        return inference.predict_fn(inference.input_fn(ticket.model_dump()), bundle)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
