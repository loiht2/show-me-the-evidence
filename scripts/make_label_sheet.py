"""Build the checker's hand-labelling sheet: 12 citations from 3 dev incidents.

The sheet shows each citation, the item it cites, and the raw series as
per-minute values read straight from the CSV files (not through the checker),
so a person can decide each test by hand. Recipes stay out of the sheet.
"""
import csv
import json
import random

import pandas as pd

from evrca.config import ANSWERS_PATH, ROOT, SPLITS_DIR, TASKS_DIR
from evrca.evidence import EvidenceLog
from evrca.snapshot import Snapshot
from evrca.splits import load_answers
from evrca.tools import build_tools

OUT = ROOT / "checker_labels"
FAULTS = ("cpu", "delay", "mem")

RULES = """Label each test P (pass) or F (fail) in labels.csv.

1 exists: a tool issued this ID (the cited item is shown below), and the citation's signal equals the item's signal.
2 in_window: the citation timestamp lies inside the incident window AND inside the item's window.
3 component: the item's component equals the candidate, and the citation names that same component.
4 direction: compare the item's mean before vs after the alert time in the raw values below
  (metric = mean; trace latency = p90 ms; trace errors = error fraction). The change is "up" if it is at
  least +10% of the before value, "down" if at most -10%, otherwise "flat". P if this equals the
  citation's direction. (Minute offsets < 0 are before the alert, >= 0 after.)
If no item with the cited ID exists, mark all four F."""


def raw_minutes(case_dir, item, inject):
    lo, hi = item["t_start"], item["t_end"]
    if item["kind"] == "metric":
        m = pd.read_csv(case_dir / "metrics.csv")
        col = item["signal"] if item["signal"] in m.columns else item["signal"] + "-90"
        s = m[(m["time"] >= lo) & (m["time"] < hi)]
        g = s.groupby((s["time"] - inject) // 60)[col].mean()
    else:
        t = pd.read_csv(case_dir / "traces.csv",
                        usecols=["startTime", "serviceName", "operationName", "duration", "statusCode"])
        t["sec"] = t["startTime"] / 1e6
        svc = "frontendservice" if item["component"] == "frontend" else item["component"]
        s = t[(t["serviceName"] == svc) & (t["operationName"] == item["signal"]) & (t["sec"] >= lo) & (t["sec"] < hi)]
        key = (s["sec"] - inject) // 60
        if item["kind"] == "trace_latency":
            g = (s["duration"] / 1000).groupby(key).quantile(0.9)
        else:
            g = (s["statusCode"].notna() & (s["statusCode"] != 0)).groupby(key).mean()
    return [(int(k), round(float(v), 4)) for k, v in g.items()]


def examples_for(answer, snap, log, tools, fault):
    root = answer["service"]
    tools["query_metrics"](service=root)
    tools["query_metrics"](service="frontend")
    tools["get_traces"](service=root, top_k=3)
    items = list(log.items.values())
    mine = [i for i in items if i.component == root]
    moving = [i for i in mine if i.direction in ("up", "down")] or mine
    strong = max(moving, key=lambda i: abs((i.after or 0) - (i.before or 0)) / max(abs(i.before or 0), 1e-9))
    other = next(i for i in mine if i.id != strong.id)
    fe = next(i for i in items if i.component == "frontend")
    t_ok = snap.inject_time + 60
    base = dict(evidence_id=strong.id, component=root, signal=strong.signal,
                direction=strong.direction if strong.direction in ("up", "down", "flat") else "flat", timestamp=t_ok)
    flip = {"up": "down", "down": "up", "flat": "up"}[base["direction"]]
    ex = [("true", base), ("flipped_direction", {**base, "direction": flip}),
          ("other_component", dict(evidence_id=fe.id, component=fe.component, signal=fe.signal,
                                   direction=fe.direction if fe.direction != "unknown" else "flat", timestamp=t_ok))]
    ex.append({"cpu": ("unissued_id", {**base, "evidence_id": "E99"}),
               "delay": ("outside_window", {**base, "timestamp": snap.window[1] + 1800}),
               "mem": ("signal_mismatch", {**base, "signal": other.signal})}[fault])
    return ex


def main() -> None:
    answers = load_answers(ANSWERS_PATH)
    dev = (SPLITS_DIR / "dev.txt").read_text().split()
    OUT.mkdir(exist_ok=True)
    rows = []
    for fault in FAULTS:
        cid = next(c for c in dev if answers[c]["fault"] == fault)
        snap, log = Snapshot(TASKS_DIR / "cases" / cid), EvidenceLog()
        tools = {f.__name__: f for f in build_tools(snap, log)}
        for recipe, cit in examples_for(answers[cid], snap, log, tools, fault):
            rows.append({"case_id": cid, "recipe": recipe, "candidate": answers[cid]["service"],
                         "citation": cit, "evidence": log.to_list(),
                         "window": list(snap.window), "inject_time": snap.inject_time})
    random.Random(7).shuffle(rows)
    sheet = ["# Checker hand-labelling sheet", "", RULES, ""]
    for n, r in enumerate(rows, 1):
        r["example_id"] = f"X{n:02d}"
        item = next((e for e in r["evidence"] if e["id"] == r["citation"]["evidence_id"]), None)
        sheet += [f"## {r['example_id']}  (incident {r['case_id']})", "",
                  f"- Incident window: {r['window'][0]}–{r['window'][1]}; alert time {r['inject_time']}",
                  f"- Candidate: **{r['candidate']}**",
                  f"- Citation: `{json.dumps(r['citation'])}`",
                  f"- Cited item: `{json.dumps(item)}`" if item else "- Cited item: **no item with this ID was issued**"]
        if item:
            mins = raw_minutes(TASKS_DIR / "cases" / r["case_id"], item, r["inject_time"])
            sheet.append("- Raw per-minute values (minute offset from alert: value): "
                         + ", ".join(f"{k}:{v}" for k, v in mins))
        sheet.append("")
    (OUT / "sheet.md").write_text("\n".join(sheet))
    with (OUT / "examples.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with (OUT / "labels.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["example_id", "exists", "in_window", "component", "direction", "labeller", "notes"])
        for r in rows:
            w.writerow([r["example_id"], "", "", "", "", "", ""])
    print(f"wrote {len(rows)} examples to {OUT}")


if __name__ == "__main__":
    main()
