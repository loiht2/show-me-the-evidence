"""Export the blind RE2-OB task view, split dev/test, seal the test set, audit for leakage.

Usage: python scripts/prepare_data.py [--skip-export]
Expects the extracted Zenodo archive at data/RE2/RE2-OB (see README).
"""
import argparse
import json
import re
import subprocess

import pandas as pd

from evrca.config import ANSWERS_PATH, DATA_DIR, DEV_ANSWERS_PATH, LEAK_REGEX, SPLITS_DIR, TASKS_DIR
from evrca.splits import load_answers, make_splits, seal

from evrca.snapshot import LEAK_PATTERN  # noqa: E402  (one definition)


def leak_hits(case_dir) -> int:
    hits = 0
    logs = case_dir / "logs.csv"
    if logs.exists():
        msgs = pd.read_csv(logs, usecols=["message"], dtype=str, keep_default_na=False)["message"]
        hits += int(msgs.str.contains(LEAK_PATTERN).sum())
    traces = case_dir / "traces.csv"
    if traces.exists():
        ops = pd.read_csv(traces, usecols=["operationName"], dtype=str, keep_default_na=False)["operationName"]
        hits += int(ops.str.contains(LEAK_PATTERN).sum())
    templates = case_dir / "log_templates.json"
    if templates.exists():
        hits += len(LEAK_PATTERN.findall(templates.read_text()))
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-export", action="store_true")
    args = ap.parse_args()
    if not args.skip_export:
        subprocess.run(["rcaeval-agent", "export", "--dataset", "re2-ob", "--out", str(DATA_DIR / "agent_tasks"),
                        "--data-root", str(DATA_DIR / "RE2" / "RE2-OB"), "--force"], check=True)
    answers = load_answers(ANSWERS_PATH)
    dev, test = make_splits(answers)
    SPLITS_DIR.mkdir(exist_ok=True)
    (SPLITS_DIR / "dev.txt").write_text("\n".join(dev) + "\n")
    (SPLITS_DIR / "test.txt").write_text("\n".join(test) + "\n")
    digest = seal(test, answers)
    (SPLITS_DIR / "test.sha256").write_text(digest + "\n")
    DEV_ANSWERS_PATH.write_text("".join(json.dumps(answers[c]) + "\n" for c in dev))

    hits, name_leaks = {}, []
    for cid in sorted(answers):
        d = TASKS_DIR / "cases" / cid
        n = leak_hits(d)
        if n:
            hits[cid] = n
        names = " ".join(p.name for p in d.iterdir())
        if answers[cid]["service"] in names or answers[cid]["fault"] in names:
            name_leaks.append(cid)
    audit = {"n_cases": len(answers), "dev": len(dev), "test": len(test), "test_sha256": digest,
             "leak_hits": hits, "file_name_leaks": name_leaks,
             "dev_per_fault": {f: sum(answers[c]["fault"] == f for c in dev)
                               for f in sorted({a["fault"] for a in answers.values()})},
             "dev_per_service": {s: sum(answers[c]["service"] == s for c in dev)
                                 for s in sorted({a["service"] for a in answers.values()})}}
    (SPLITS_DIR / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
