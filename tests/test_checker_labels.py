import csv
import json

import pytest

from evrca.checker import TESTS, check_citation
from evrca.config import ROOT, TASKS_DIR
from evrca.evidence import EvidenceLog
from evrca.schema import Citation
from evrca.snapshot import Snapshot

pytestmark = pytest.mark.data
LABELS = ROOT / "checker_labels" / "labels.csv"
EXAMPLES = ROOT / "checker_labels" / "examples.jsonl"


def labelled_examples():
    if not (LABELS.exists() and EXAMPLES.exists() and TASKS_DIR.exists()):
        pytest.skip("labels or data missing")
    labels = {r["example_id"]: r for r in csv.DictReader(LABELS.open()) if r["exists"].strip()}
    if not labels:
        pytest.skip("labels.csv not filled in yet")
    rows = [json.loads(line) for line in EXAMPLES.read_text().splitlines() if line.strip()]
    return [(r, labels[r["example_id"]]) for r in rows if r["example_id"] in labels]


def disagreements():
    out = []
    for ex, lab in labelled_examples():
        v = check_citation(Citation(**ex["citation"]), ex["candidate"], EvidenceLog.from_list(ex["evidence"]),
                           Snapshot(TASKS_DIR / "cases" / ex["case_id"]))
        for t in TESTS:
            human = lab[t].strip().upper().startswith("P")
            if v.tests[t] != human:
                out.append({"example": ex["example_id"], "test": t, "checker": v.tests[t], "human": human})
    return out


def test_checker_agrees_with_hand_labels():
    assert disagreements() == []
