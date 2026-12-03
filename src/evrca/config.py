"""Paths and constants shared by every module."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("EVRCA_DATA", ROOT / "data"))
TASKS_DIR = DATA_DIR / "agent_tasks" / "re2-ob"
ANSWERS_PATH = DATA_DIR / "agent_tasks" / "re2-ob.answers.jsonl"
DEV_ANSWERS_PATH = DATA_DIR / "agent_tasks" / "re2-ob.dev.answers.jsonl"
SPLITS_DIR = ROOT / "splits"
RUNS_DIR = ROOT / "runs"
RESULTS_DIR = ROOT / "results"
MANIFEST_PATH = ROOT / "testbeds" / "online-boutique" / "kubernetes-manifests-v0.9.0.yaml"

MAIN_MODEL = "gemini-3.1-flash-lite"   # frozen on 4 Dec (prereg/2026-12-04-claims-and-decision-rules.md)
ALERT_SERVICE = "frontend"   # the user-facing service; hop distance is measured from here
REL_CHANGE = 0.10            # relative change of the mean needed to call a series "up" or "down"
MAX_TOOL_CHARS = int(os.environ.get("EVRCA_MAX_TOOL_CHARS", 6000))  # ~1,500 tokens per tool result (proposal §12)
TOOL_BUDGET = int(os.environ.get("EVRCA_TOOL_BUDGET", 15))          # tool calls per investigation

# Words that would reveal how a fault was injected (proposal §6, "No leakage").
LEAK_REGEX = r"stress-ng|chaos|netem|tc qdisc|toxiproxy|pumba|chaosblade"
