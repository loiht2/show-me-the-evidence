"""Checker stress test: plant errors in real, checker-passing citations and measure false passes.

CPU only, deterministic. Writes results/checker_stress.json and results/checker_stress.md.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from evrca.checker import TESTS, check_citation  # noqa: E402
from evrca.components import normalize_component  # noqa: E402
from evrca.config import TASKS_DIR  # noqa: E402
from evrca.evidence import EvidenceLog, direction_of  # noqa: E402
from evrca.schema import Citation  # noqa: E402
from evrca.snapshot import Snapshot  # noqa: E402

KINDS = ("CLEAN", "UNISSUED", "SIGNAL", "WINDOW", "COMPONENT", "DIRECTION")
EXPECTED = {"CLEAN": None, "UNISSUED": "exists", "SIGNAL": "exists", "WINDOW": "in_window",
            "COMPONENT": "component", "DIRECTION": "direction"}
THRESHOLDS = (0.05, 0.10, 0.15, 0.20)
FLIP = {"up": "down", "down": "up", "flat": "up"}


def _with(c: Citation, **kw) -> Citation:
    return Citation(**{**c.model_dump(), **kw})


def corrupt_unissued(c: Citation) -> Citation:
    return _with(c, evidence_id="E999")


def corrupt_signal(c: Citation, log: EvidenceLog):
    """Replace the signal by that of the first item whose signal differs; None if there is none."""
    for it in log.items.values():
        if it.signal != c.signal:
            return _with(c, signal=it.signal)
    return None


def corrupt_window(c: Citation, snap: Snapshot) -> Citation:
    return _with(c, timestamp=int(snap.window[1]) + 600)


def corrupt_component(c: Citation, candidate: str, log: EvidenceLog):
    """Cite the first item of another component for `candidate`; None if there is none."""
    cand = normalize_component(candidate)
    for it in log.items.values():
        if normalize_component(it.component) != cand:
            d = it.direction if it.direction in ("up", "down", "flat") else "flat"
            return Citation(evidence_id=it.id, component=it.component, signal=it.signal, direction=d,
                            timestamp=(it.t_start + it.t_end) // 2)
    return None


def corrupt_direction(c: Citation) -> Citation:
    return _with(c, direction=FLIP[c.direction])


def build_corruptions(c: Citation, candidate: str, log: EvidenceLog, snap: Snapshot) -> dict:
    return {"CLEAN": c, "UNISSUED": corrupt_unissued(c), "SIGNAL": corrupt_signal(c, log),
            "WINDOW": corrupt_window(c, snap), "COMPONENT": corrupt_component(c, candidate, log),
            "DIRECTION": corrupt_direction(c)}


def new_stats() -> dict:
    return {"n": 0, "pass_all": 0, "expected_failed": 0, "unexpected": {t: 0 for t in TESTS}}


def record(stats: dict, kind: str, verdict) -> None:
    s = stats[kind]
    s["n"] += 1
    s["pass_all"] += int(verdict.passed)
    exp = EXPECTED[kind]
    if exp is not None:
        s["expected_failed"] += int(not verdict.tests[exp])
    for t in TESTS:
        if t != exp and not verdict.tests[t]:
            s["unexpected"][t] += 1


def direction_at(snap: Snapshot, item, rel: float) -> str:
    return direction_of(*snap.measure(item.kind, item.component, item.signal, item.t_start, item.t_end), rel=rel)


def main() -> None:
    t0 = time.time()
    stats = {k: new_stats() for k in KINDS}
    examples = []   # false passes
    sweep = {f"{t:.2f}": 0 for t in THRESHOLDS}   # clean citations whose direction verdict differs from 0.10
    n_clean = 0
    ids = [x.strip() for x in (ROOT / "splits" / "dev.txt").read_text().split() if x.strip()]
    for cid in ids:
        rec = json.loads((ROOT / "runs/react_checker/gemini-3.1-flash-lite" / f"{cid}.json").read_text())
        log = EvidenceLog.from_list(rec["evidence"])
        snap = Snapshot(TASKS_DIR / "cases" / cid)
        for cand in (rec.get("report") or {}).get("candidates", []):
            for raw in cand.get("citations", []):
                c = Citation(**raw)
                item = log.get(c.evidence_id)
                for kind, cc in build_corruptions(c, cand["component"], log, snap).items():
                    if cc is None:
                        continue
                    v = check_citation(cc, cand["component"], log, snap)
                    record(stats, kind, v)
                    if kind != "CLEAN" and v.passed and len(examples) < 20:
                        examples.append({"case": cid, "kind": kind, "candidate": cand["component"],
                                         "original": c.model_dump(), "corrupted": cc.model_dump()})
                n_clean += 1
                base = c.direction == direction_at(snap, item, 0.10)
                for t in THRESHOLDS:
                    if (c.direction == direction_at(snap, item, t)) != base:
                        sweep[f"{t:.2f}"] += 1

    # hand-labelled examples
    labels = {r["example_id"]: r for r in csv.DictReader(open(ROOT / "checker_labels/labels.csv"))}
    lab = {f"{t:.2f}": {"agree": 0, "n": 0} for t in THRESHOLDS}
    x10 = {}
    snaps = {}
    for line in open(ROOT / "checker_labels/examples.jsonl"):
        ex = json.loads(line)
        log = EvidenceLog.from_list(ex["evidence"])
        snap = snaps.setdefault(ex["case_id"], Snapshot(TASKS_DIR / "cases" / ex["case_id"]))
        c = Citation(**ex["citation"])
        item = log.get(c.evidence_id)
        human = labels[ex["example_id"]]["direction"]
        if item is None:   # unissued id: the checker fails every test, direction included
            b = a = None
        else:
            b, a = snap.measure(item.kind, item.component, item.signal, item.t_start, item.t_end)
        for t in THRESHOLDS:
            verdict = "P" if item is not None and direction_at(snap, item, t) == c.direction else "F"
            lab[f"{t:.2f}"]["n"] += 1
            lab[f"{t:.2f}"]["agree"] += int(verdict == human)
            if ex["example_id"] == "X10":
                x10[f"{t:.2f}"] = {"verdict": verdict, "direction": direction_at(snap, item, t)}
        if ex["example_id"] == "X10":
            x10.update({"before": b, "after": a, "rel_change": (a - b) / abs(b), "claimed": c.direction,
                        "human": human})

    kinds_out = {}
    for k in KINDS:
        s = stats[k]
        kinds_out[k] = {**s, "false_pass_rate": (s["pass_all"] / s["n"]) if s["n"] and k != "CLEAN" else None,
                        "false_reject_rate": ((s["n"] - s["pass_all"]) / s["n"]) if s["n"] and k == "CLEAN" else None}
    out = {"n_dev_incidents": len(ids), "n_citations": n_clean, "kinds": kinds_out, "false_pass_examples": examples,
           "threshold_sweep": {"dev_citations_changed_vs_0.10": sweep, "n": n_clean,
                               "labelled_direction_agreement": lab, "X10": x10},
           "runtime_s": round(time.time() - t0, 1)}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/checker_stress.json").write_text(json.dumps(out, indent=2))

    md = ["# Checker stress test", "", "| kind | n | pass all 4 | expected test failed | unexpected failures |",
          "|---|---|---|---|---|"]
    for k in KINDS:
        s = kinds_out[k]
        un = ", ".join(f"{t}:{v}" for t, v in s["unexpected"].items() if v) or "-"
        md.append(f"| {k} | {s['n']} | {s['pass_all']} | {s['expected_failed'] if EXPECTED[k] else '-'} | {un} |")
    md += ["", "| direction threshold | dev citations whose verdict differs from 0.10 | labelled direction agreement (of 12) |",
           "|---|---|---|"]
    for t in THRESHOLDS:
        key = f"{t:.2f}"
        md.append(f"| {key} | {sweep[key]} / {n_clean} | {lab[key]['agree']} |")
    fp = {k: kinds_out[k]["pass_all"] for k in KINDS if k != "CLEAN"}
    fr = kinds_out["CLEAN"]["false_reject_rate"]
    md += ["", f"False passes per planted-error kind: {fp}; false-reject rate on clean citations: {fr:.3f}.",
           f"Moving the direction threshold from 0.10 to 0.05 or 0.20 changes the direction verdict of "
           f"{sweep['0.05']} and {sweep['0.20']} of {n_clean} dev citations.",
           f"Example X10 changes {x10['rel_change']:+.3f} (claimed {x10['claimed']}, human {x10['human']}): "
           + ", ".join(f"t={k}: {x10[k]['verdict']}" for k in sweep) + "."]
    (ROOT / "results/checker_stress.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
