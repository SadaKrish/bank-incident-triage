"""Used by the workflows: write approval.json for a model file."""
import argparse
import json
from pathlib import Path

import registry

p = argparse.ArgumentParser()
p.add_argument("--status", required=True)
p.add_argument("--model", required=True)
p.add_argument("--by", default="")
p.add_argument("--run-url", default="")
p.add_argument("--comment", default="")
a = p.parse_args()
model = Path(a.model)
record = registry.approval_record(a.status, model.read_bytes(), a.by, a.run_url, a.comment)
(model.parent / "approval.json").write_text(json.dumps(record, indent=2))
print(json.dumps(record, indent=2))
