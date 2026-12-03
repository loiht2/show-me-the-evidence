#!/usr/bin/env bash
# One LLM job at a time; retries provider errors patiently. Usage:
#   scripts/run_queue.sh <method> <split> [extra run_method args...]
# Env: EVRCA_CREDENTIALS must be set. Stops when no incident has an api/bug error, or after MAX_PASSES.
set -u
cd "$(dirname "$0")/.."
METHOD="$1"; SPLIT="$2"; shift 2
MAX_PASSES="${MAX_PASSES:-12}"; SLEEP_S="${SLEEP_S:-900}"; MODEL="${MODEL:-gemini-3.1-flash-lite}"
LOG="runs/queue_${METHOD}_${SPLIT}.log"
exec 9>runs/.llm.lock
flock 9
for pass in $(seq 1 "$MAX_PASSES"); do
  echo "=== pass $pass $(date -Is)" >> "$LOG"
  .venv/bin/python scripts/run_method.py --method "$METHOD" --split "$SPLIT" --model "$MODEL" --retry-errors "$@" >> "$LOG" 2>&1
  left=$(.venv/bin/python - "$METHOD" "$MODEL" "$SPLIT" "$@" <<'PY'
import json, sys
from pathlib import Path
method, model, split = sys.argv[1:4]
extra = sys.argv[4:]
tag = model.replace("/", "_")
if "--repeat" in extra:
    tag += f"__r{extra[extra.index('--repeat') + 1]}"
ids = Path(f"splits/{split}.txt").read_text().split()
if "--cases" in extra:
    i = extra.index("--cases"); ids = [x for x in extra[i + 1:] if not x.startswith("--")]
d = Path("runs") / method / tag
bad = 0
for i in ids:
    p = d / f"{i}.json"
    if not p.exists():
        bad += 1; continue
    e = json.loads(p.read_text()).get("error")
    if e and e["kind"] in ("api", "bug"):
        bad += 1
print(bad)
PY
)
  echo "left=$left" >> "$LOG"
  [ "$left" = "0" ] && { echo "DONE $(date -Is)" >> "$LOG"; exit 0; }
  sleep "$SLEEP_S"
done
echo "GAVE UP after $MAX_PASSES passes, left=$left $(date -Is)" >> "$LOG"; exit 1
