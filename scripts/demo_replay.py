"""Replay one recorded investigation and re-run the evidence checker on the raw data (no model calls).

Shows, in order: the incident, every tool call with the evidence items it issued, each answer the
agent gave, the checker's four tests on every cited item (re-measured on the snapshot), the feedback
the agent received, and the final outcome. The label is shown only at the end.

  .venv/bin/python scripts/demo_replay.py                      # re2-ob-0037, full agent
  .venv/bin/python scripts/demo_replay.py re2-ob-0037 --method react_checker
  .venv/bin/python scripts/demo_replay.py --step               # wait for Enter between steps
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from evrca.checker import TESTS, check_citation, feedback_message, ReportVerdict
from evrca.components import normalize_component
from evrca.config import ANSWERS_PATH, DEV_ANSWERS_PATH, RUNS_DIR, TASKS_DIR
from evrca.evidence import EvidenceLog
from evrca.runner_parse import parse_report
from evrca.snapshot import Snapshot

MODEL = "gemini-3.1-flash-lite"
NAMES = {"b2": "ReAct (B2)", "b2_cite": "B2-cite", "react_checker": "ReAct + checker", "full": "Full agent"}
SHOW_ITEMS = 5
COLOR = sys.stdout.isatty()


def c(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else str(text)


def bold(t): return c(t, "1")
def dim(t): return c(t, "2")
def green(t): return c(t, "32")
def red(t): return c(t, "31")
def cyan(t): return c(t, "36")
def yellow(t): return c(t, "33")


def num(x) -> str:
    if x is None:
        return "-"
    a = abs(x)
    for div, suf in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if a >= div:
            return f"{x / div:.3g}{suf}"
    return f"{x:.3g}"


def utc(ts: int) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


class Show:
    def __init__(self, step: bool, pause: float):
        self.step, self.pause, self.n = step, pause, 0

    def section(self, title: str) -> None:
        if self.n:
            if self.step:
                input(dim("\n  [Enter] next step "))
            elif self.pause:
                time.sleep(self.pause)
        self.n += 1
        print("\n" + bold(cyan(f"[{self.n}] {title}")))


def item_line(it) -> str:
    return (f"    {bold(f'{it.id:>4}')}  {it.component:<22.22} {it.signal:<44.44} "
            f"{num(it.before):>7} -> {num(it.after):<7} {it.direction}")


def check_answer(raw, log: EvidenceLog, snap: Snapshot) -> tuple[ReportVerdict | None, object]:
    report = parse_report(raw)
    if report is None or report.status != "diagnosed" or not report.candidates:
        print("    " + yellow(f"status: {getattr(report, 'status', 'unparseable')}"))
        return None, report
    per_rank = []
    for rank, cand in enumerate(report.candidates[:3], 1):
        print(f"    #{rank} {bold(cand.component)} ({cand.fault_type})  cites {len(cand.citations)} item(s)")
        per_rank.append([(cit, check_citation(cit, cand.component, log, snap)) for cit in cand.citations])
    if any(per_rank):
        print(dim("\n    The checker re-measures every cited item on the raw data:"))
    for rank, rows in enumerate(per_rank, 1):
        for cit, v in rows:
            it = log.get(cit.evidence_id)
            if it is not None:
                b, a = snap.measure(it.kind, it.component, it.signal, it.t_start, it.t_end)
                what = f"{it.component} / {it.signal}"
            else:
                b = a = None
                what = "(no such item)"
            marks = " ".join((green("✓ ") if v.tests[t] else red("✗ ")) + t for t in TESTS)
            print(f"    {bold(f'{cit.evidence_id:>4}')} for #{rank} {v.candidate:<16.16} {what:<58.58} "
                  f"{num(b):>7} -> {num(a):<7} claimed {cit.direction:<4}")
            print(f"           {marks}")
            for r in v.reasons:
                print("           " + red(r))
    top = [v for _, v in per_rank[0]]
    verdict = ReportVerdict([v for rows in per_rank for _, v in rows], top, bool(top) and all(v.passed for v in top))
    return verdict, report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case", nargs="?", default="re2-ob-0037")
    ap.add_argument("--method", default="full", choices=list(NAMES))
    ap.add_argument("--step", action="store_true", help="wait for Enter between steps")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds to wait between steps")
    ap.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    args = ap.parse_args()
    global COLOR
    COLOR = {"auto": COLOR, "always": True, "never": False}[args.color]

    rec = json.loads((RUNS_DIR / args.method / MODEL / f"{args.case}.json").read_text())
    task = json.loads((TASKS_DIR / "cases" / args.case / "task.json").read_text())
    snap = Snapshot(TASKS_DIR / "cases" / args.case)
    log = EvidenceLog.from_list(rec["evidence"])
    show = Show(args.step, args.pause)

    show.section("The incident")
    w = task["standard_window"]
    print(f"    {args.case} · {task['system']} · alert at {utc(task['inject_time'])}")
    print(f"    window {utc(w['start'])[11:19]} to {utc(w['end'])[11:19]} · {len(task['candidate_services'])} candidate services")
    print(f"    method: {bold(NAMES[args.method])} · model {rec.get('model_version') or rec['model']} · label hidden")

    items = sorted(log.items.values(), key=lambda it: int(it.id[1:]))
    k, attempt, verdict = 0, 0, None
    show.section("The agent investigates with read-only tools")
    for call in rec.get("trajectory", []):
        if call["tool"] == "set_model_response":
            raw = rec["attempts"][attempt] if attempt < len(rec.get("attempts") or []) else call["args"]
            attempt += 1
            show.section(f"Answer {attempt}")
            verdict, _ = check_answer(raw, log, snap)
            if verdict is not None and verdict.all_passed:
                print("\n    " + green(bold("All tests pass: the answer goes to the engineer.")))
            elif verdict is not None:
                print("\n    " + red(bold("Rejected.")) + dim(" The agent receives this message:"))
                for line in feedback_message(verdict).splitlines():
                    print("      " + dim(line))
            continue
        a = call.get("args") or {}
        service = a.get("service") or a.get("component")
        print(f"\n  {yellow('->')} {bold(call['tool'])}({', '.join(f'{x}={y}' for x, y in a.items())})")
        if call["tool"] == "get_neighbors":
            print(dim("    returns the services it calls and is called by (no evidence items)"))
            continue
        issued = []
        while k < len(items) and items[k].tool == call["tool"] and (
                service is None or normalize_component(items[k].component) == normalize_component(service)):
            issued.append(items[k])
            k += 1
        for it in issued[:SHOW_ITEMS]:
            print(item_line(it))
        if len(issued) > SHOW_ITEMS:
            print(dim(f"    ... {len(issued) - SHOW_ITEMS} more items"))

    show.section("Outcome")
    final = parse_report(rec.get("report"))
    if final is not None and final.status == "diagnosed" and final.candidates:
        top = final.candidates[0]
        ok = verdict is not None and verdict.top1_verified
        print(f"    reported: {bold(top.component)} ({top.fault_type})" + (green("  evidence verified") if ok else ""))
    else:
        print("    reported: " + yellow(bold("insufficient evidence")) + " (a human decides)")
    answers = {}
    for p in (DEV_ANSWERS_PATH, ANSWERS_PATH):
        if Path(p).exists():
            for line in Path(p).read_text().splitlines():
                if line.strip():
                    x = json.loads(line)
                    answers[x["case_id"]] = x
    if args.case in answers:
        print(f"    label:    {bold(answers[args.case]['service'])} ({answers[args.case]['fault']})")
    print(dim("\n    No model was called: the run is replayed from its record and every check is recomputed."))


if __name__ == "__main__":
    main()
