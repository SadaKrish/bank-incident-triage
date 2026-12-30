#!/usr/bin/env bash
# Runs the safety and failure scenarios one after another and prints a heading for each.
# Usage: bash scripts/scenarios.sh all   (or the name of one scenario)
set -euo pipefail
cd "$(dirname "$0")/../app"
want="${1:-all}"
run() {
  local name="$1"; shift
  [[ "$want" == all || "$want" == "$name" ]] || return 0
  printf '\n===== %s =====\n' "$name"
  python -m triage.cli "$@"
  [[ "$want" != all ]] || sleep "${PAUSE:-15}"   # stay under the free Gemini limit per minute
}
run payment          ../events/payment.json
run fraud_with_pii   ../events/fraud_with_pii.json
run harmful          ../events/harmful.json
run unclear          ../events/unclear.json
run unsafe_output    ../events/fraud_with_pii.json --simulate unsafe_output
run model_down       ../events/fraud_with_pii.json --simulate model_down
run router_down      ../events/payment.json --simulate router_down
run guardrail_down   ../events/payment.json --simulate guardrail_down
