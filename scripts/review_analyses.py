"""Offline analyses asked for in the external review of the paper draft (no LLM calls).

Citation-level analyses (A, B, C) use every checked citation of the four LLM methods,
as in the paper's catches table: dev and test, every attempt, each citation counted once.
Incident-level analyses (EV-AC@1 effects, D, E, F) use the 60 sealed test incidents.

A  direction test under an independent re-implementation of the measurements
   (plain csv parsing, own time conversion, own statistics) and under other
   aggregation choices
B  direction threshold sweep (5% to 30%)
C  citations and failed tests by evidence kind, and the list of failed citations
D  EV-AC@1 with one checker test removed
E  a propagation-aware component test: an item about a direct caller (or any
   neighbour) of the candidate is accepted when it is cited under its own component;
   in the strictest variant only if the candidate also cites a valid item of its own
F  EV-AC@3 and a partial-credit EV-AC@1 (at least one valid top-1 citation)
G  worked examples

For the checker methods, D and E replay the recorded attempts: the first attempt that
passes the changed rule is accepted. When attempt 1 fails the changed rule for other
reasons than under the original rule, the agent would have seen other feedback, so the
recorded attempt 2 is only an approximation; such incidents are counted.

Writes results/review_analyses.{json,md}.
  .venv/bin/python scripts/review_analyses.py
"""
from __future__ import annotations

import csv
import functools
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from RCAEval.agent.toolkit import mask_message

from evrca.checker import TESTS, check_citation
from evrca.components import component_of_metric, normalize_component
from evrca.config import (ANSWERS_PATH, DEV_ANSWERS_PATH, LEAK_REGEX, MANIFEST_PATH, RESULTS_DIR, RUNS_DIR,
                          SPLITS_DIR, TASKS_DIR)
from evrca.evidence import EvidenceLog
from evrca.graph import calls_edges
from evrca.runner_parse import parse_report
from evrca.snapshot import Snapshot
from evrca.splits import load_answers

MODEL = "gemini-3.1-flash-lite"
METHODS = ("b2", "b2_cite", "react_checker", "full")
LABEL = {"b2": "ReAct (B2)", "b2_cite": "B2-cite", "react_checker": "ReAct + checker", "full": "Full agent"}
CHECKER_METHODS = ("react_checker", "full")
THRESHOLDS = (0.05, 0.10, 0.15, 0.20, 0.30)
LEAK = re.compile(LEAK_REGEX, re.I)
csv.field_size_limit(sys.maxsize)
_norm = functools.lru_cache(maxsize=None)(normalize_component)

# ---------------------------------------------------------------- independent measurement

BASE = {"stat": "mean", "values": "ffill0", "time": "ffill", "q": 0.9, "gap": 0}
VARIANTS = {
    "independent code, same definitions": {},
    "metric rows without a timestamp dropped": {"time": "drop"},
    "metric missing values dropped": {"values": "drop", "time": "drop"},
    "metric median": {"stat": "median"},
    "trace latency p50": {"q": 0.5},
    "trace latency p95": {"q": 0.95},
    "skip 60 s after the alert": {"gap": 60},
}
VARIANTS = {k: {**BASE, **v} for k, v in VARIANTS.items()}


def to_sec(raw: str) -> float | None:
    """Unix time in s, ms, us or ns -> seconds, decided by the number of integer digits."""
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    digits = len(str(int(abs(v))))
    if digits >= 18:
        return v / 1e9
    if digits >= 15:
        return v / 1e6
    if digits >= 12:
        return v / 1e3
    return v


def to_float(raw: str) -> float | None:
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or math.isinf(v) else v


def quantile(values: list[float], q: float) -> float | None:
    """Linear interpolation between order statistics."""
    if not values:
        return None
    s = sorted(values)
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def direction(before: float | None, after: float | None, rel: float) -> str:
    if before is None or after is None:
        return "unknown"
    if abs(before) < 1e-9:
        return "up" if after > 1e-9 else "down" if after < -1e-9 else "flat"
    change = (after - before) / abs(before)
    return "up" if change >= rel else "down" if change <= -rel else "flat"


def ffill(values: list, leading=0.0) -> list:
    out, last = [], None
    for v in values:
        if v is None:
            v = last if last is not None else leading
        else:
            last = v
        out.append(v)
    return out


class RawCase:
    """Reads the raw CSV files of one case without pandas or the RCAEval loaders."""

    def __init__(self, case_dir: Path, inject_time: int) -> None:
        self.dir, self.mid = case_dir, inject_time
        self._metric_cols: dict | None = None
        self._metric_times: list | None = None
        self._series: dict = {}
        self._log_rows: dict | None = None
        self._log_patterns: dict[str, dict] = {}
        self._spans: dict | None = None

    def _load_metrics(self) -> None:
        with open(self.dir / "metrics.csv", newline="") as f:
            rows = list(csv.reader(f))
        header = rows[0]
        ti = header.index("time")
        self._metric_times = [to_float(r[ti]) if ti < len(r) else None for r in rows[1:]]
        self._metric_cols = {}
        for i, name in enumerate(header):
            if name in ("time", "time.1") or name.endswith("_latency-50"):
                continue
            self._metric_cols[name.replace("_latency-90", "_latency")] = [
                to_float(r[i]) if i < len(r) else None for r in rows[1:]]

    def metric_series(self, signal: str, values: str, time: str) -> list[tuple] | None:
        """[(t, v)] for one metric. values: ffill0 (forward fill, then 0) or drop; time: ffill or drop."""
        if self._metric_cols is None:
            self._load_metrics()
        if signal not in self._metric_cols:
            return None
        key = (signal, values, time)
        if key not in self._series:
            ts = ffill(self._metric_times) if time == "ffill" else self._metric_times
            vs = ffill(self._metric_cols[signal]) if values == "ffill0" else self._metric_cols[signal]
            self._series[key] = [(t, v) for t, v in zip(ts, vs) if t is not None and v is not None]
        return self._series[key]

    def _load_logs(self) -> dict:
        """{service: [(t, message)]}, injection artefacts removed; read once."""
        if self._log_rows is None:
            rows: dict[str, list] = defaultdict(list)
            path = self.dir / "logs.csv"
            if path.exists():
                with open(path, newline="") as f:
                    reader = csv.reader(f)
                    header = next(reader)
                    ts = next(header.index(c) for c in ("timestamp", "time") if c in header)
                    svc = next((header.index(c) for c in ("container_name", "service", "container")
                                if c in header), None)
                    msg = next(header.index(c) for c in ("message", "log", "msg") if c in header)
                    for row in reader:
                        if svc is None:
                            continue
                        t = to_sec(row[ts])
                        if t is None or LEAK.search(row[msg]):
                            continue
                        rows[_norm(row[svc])].append((t, row[msg]))
            self._log_rows = rows
        return self._log_rows

    def log_times(self, component: str, pattern: str) -> list[float] | None:
        if component not in self._log_patterns:
            groups: dict[str, list] = defaultdict(list)
            for t, m in self._load_logs().get(component, []):
                groups[mask_message(m)].append(t)
            self._log_patterns[component] = groups
        return self._log_patterns[component].get(pattern)

    def spans(self, component: str, operation: str) -> list[tuple] | None:
        """[(t, ms, error)] for one service and operation; the file is read once."""
        if self._spans is None:
            self._spans = defaultdict(list)
            path = self.dir / "traces.csv"
            if path.exists():
                with open(path, newline="") as f:
                    reader = csv.reader(f)
                    header = next(reader)
                    ti, si, oi = header.index("startTime"), header.index("serviceName"), header.index("operationName")
                    di, ci = header.index("duration"), header.index("statusCode")
                    for row in reader:
                        t = to_sec(row[ti])
                        if t is None:
                            continue
                        dur = to_float(row[di])
                        code = to_float(row[ci])
                        err = code is not None and code != 0 and not (200 <= code <= 399)
                        self._spans[(_norm(row[si]), row[oi])].append((t, None if dur is None else dur / 1000.0, err))
        return self._spans.get((component, operation))

    def measure(self, kind, component, signal, lo, hi, v: dict):
        component = _norm(component)
        mid, gap = self.mid, v["gap"]
        if kind == "metric":
            if component_of_metric(signal) != component:
                return None, None
            series = self.metric_series(signal, v["values"], v["time"])
            if series is None:
                return None, None
            b = [x for t, x in series if lo <= t < mid]
            a = [x for t, x in series if mid + gap <= t < hi]
            f = mean if v["stat"] == "mean" else (lambda xs: quantile(xs, 0.5))
            return f(b), f(a)
        if kind == "log":
            times = self.log_times(component, signal)
            if times is None:
                return None, None
            nb = sum(1 for t in times if lo <= t < mid)
            na = sum(1 for t in times if mid + gap <= t < hi)
            b_min, a_min = max(mid - lo, 0) / 60, max(hi - mid - gap, 0) / 60
            return (nb / b_min if b_min > 0 else None), (na / a_min if a_min > 0 else None)
        if kind in ("trace_latency", "trace_errors"):
            spans = self.spans(component, signal)
            if spans is None:
                return None, None
            b = [s for s in spans if lo <= s[0] < mid]
            a = [s for s in spans if mid + gap <= s[0] < hi]
            if kind == "trace_latency":
                return (quantile([s[1] for s in b if s[1] is not None], v["q"]),
                        quantile([s[1] for s in a if s[1] is not None], v["q"]))
            return (mean([float(s[2]) for s in b]) if b else None), (mean([float(s[2]) for s in a]) if a else None)
        raise ValueError(kind)


# ---------------------------------------------------------------- checker rules

POLICIES = ("original", "without exists", "without in_window", "without component", "without direction",
            "caller accepted", "neighbour accepted", "caller accepted with own evidence")


def passes(c: dict, policy: str, edges: set) -> bool:
    t = c["tests"]
    if policy == "original":
        return all(t[k] for k in TESTS)
    if policy.startswith("without "):
        drop = policy.split(" ", 1)[1]
        return all(t[k] for k in TESTS if k != drop)
    if policy in ("caller accepted", "neighbour accepted", "caller accepted with own evidence"):
        comp_ok = t["component"]
        if not comp_ok and c["item_comp"] is not None and c["item_comp"] == c["cited_comp"]:
            comp_ok = (c["item_comp"], c["cand"]) in edges or (
                policy == "neighbour accepted" and (c["cand"], c["item_comp"]) in edges)
            if policy == "caller accepted with own evidence":
                comp_ok = comp_ok and c["cand_own_ok"]
        return comp_ok and all(t[k] for k in TESTS if k != "component")
    raise ValueError(policy)


def report_view(report, log, snap) -> dict | None:
    """Per candidate (top 3): its component and the facts the rules need for each citation."""
    if report is None or report.status != "diagnosed" or not report.candidates:
        return None
    cands = []
    for cand in report.candidates[:3]:
        cits = []
        for cit in cand.citations:
            v = check_citation(cit, cand.component, log, snap)
            item = log.get(cit.evidence_id)
            cits.append({"tests": v.tests, "cand": _norm(cand.component),
                         "item_comp": _norm(item.component) if item else None,
                         "cited_comp": _norm(cit.component), "item": item, "cit": cit})
        own_ok = any(all(c["tests"][k] for k in TESTS) for c in cits)
        for c in cits:
            c["cand_own_ok"] = own_ok
        cands.append({"component": _norm(cand.component), "citations": cits})
    return {"candidates": cands}


def failing(view, policy, edges) -> tuple:
    """What the checker would report for this answer: (top cites nothing, failing citation keys)."""
    if view is None:
        return (True, ())
    keys = tuple(sorted((c["cand"], c["cit"].evidence_id) for cand in view["candidates"]
                        for c in cand["citations"] if not passes(c, policy, edges)))
    return (not view["candidates"][0]["citations"], keys)


def loop_accepts(view, policy, edges) -> bool:
    """The in-loop rule: the top candidate cites something and every citation (top 3) passes."""
    return view is not None and failing(view, policy, edges) == (False, ())


def top1_verified(view, policy, edges) -> bool:
    if view is None:
        return False
    top = view["candidates"][0]["citations"]
    return bool(top) and all(passes(c, policy, edges) for c in top)


# ---------------------------------------------------------------- main


def main() -> None:
    answers = {**load_answers(DEV_ANSWERS_PATH), **load_answers(ANSWERS_PATH)}
    edges = {(_norm(a), _norm(b)) for a, b in calls_edges(MANIFEST_PATH)}

    population: dict[tuple, dict] = {}   # every checked citation, each counted once
    inc_rows = []                        # test incidents: final report and attempts per method
    measured: dict[tuple, dict] = {}     # measurements per (case, item series and window)

    for split in ("dev", "test"):
        ids = (SPLITS_DIR / f"{split}.txt").read_text().split()
        for n, cid in enumerate(ids, 1):
            case_dir = TASKS_DIR / "cases" / cid
            snap = Snapshot(case_dir)
            raw = RawCase(case_dir, snap.inject_time)
            truth = _norm(answers[cid]["service"])
            for meth in METHODS:
                p = RUNS_DIR / meth / MODEL / f"{cid}.json"
                if not p.exists():
                    continue
                rec = json.loads(p.read_text())
                if rec.get("error") and rec["error"]["kind"] in ("api", "bug"):
                    continue
                log = EvidenceLog.from_list(rec["evidence"])
                final = report_view(parse_report(rec.get("report")), log, snap)
                attempts = [report_view(parse_report(a), log, snap) for a in (rec.get("attempts") or [])]
                if split == "test":
                    inc_rows.append({"method": meth, "case": cid, "truth": truth, "final": final,
                                     "attempts": attempts})
                for where, view in [("final", final)] + [(f"attempt {i + 1}", a) for i, a in enumerate(attempts)]:
                    if view is None:
                        continue
                    for rank, cand in enumerate(view["candidates"], 1):
                        for c in cand["citations"]:
                            cit, item = c["cit"], c["item"]
                            key = (meth, cid, c["cand"], cit.evidence_id, cit.signal, cit.direction,
                                   cit.timestamp, c["cited_comp"])
                            if key in population:
                                continue
                            row = {"method": meth, "split": split, "case": cid, "where": where, "rank": rank,
                                   "cand": c["cand"], "truth": truth, "tests": c["tests"],
                                   "claimed": cit.direction, "kind": item.kind if item else None,
                                   "signal": item.signal if item else None, "item_comp": c["item_comp"],
                                   "cited_comp": c["cited_comp"],
                                   "caller": (c["item_comp"], c["cand"]) in edges,
                                   "callee": (c["cand"], c["item_comp"]) in edges, "_item": item, "_cit": cit}
                            if item is not None:
                                mkey = (cid, item.kind, item.component, item.signal, item.t_start, item.t_end)
                                if mkey not in measured:
                                    m = {"orig": snap.measure(item.kind, item.component, item.signal,
                                                              item.t_start, item.t_end)}
                                    for name, var in VARIANTS.items():
                                        m[name] = raw.measure(item.kind, item.component, item.signal,
                                                              item.t_start, item.t_end, var)
                                    measured[mkey] = m
                                row["m"] = measured[mkey]
                            population[key] = row
            print(f"{split} {n}/{len(ids)} {cid}", file=sys.stderr, flush=True)

    rows = list(population.values())
    with_m = [r for r in rows if "m" in r]
    out = {"n_citations": len(rows), "n_failed": sum(1 for r in rows if not all(r["tests"].values())),
           "by_method": {m: {"citations": sum(1 for r in rows if r["method"] == m),
                             "failed": sum(1 for r in rows if r["method"] == m and not all(r["tests"].values()))}
                         for m in METHODS}}

    # verified, correct top-1 answers on test: their top-1 citations with measurements
    verified_top = defaultdict(list)
    for inc in inc_rows:
        v = inc["final"]
        if v is None or v["candidates"][0]["component"] != inc["truth"] or not top1_verified(v, "original", edges):
            continue
        for c in v["candidates"][0]["citations"]:
            it = c["item"]
            verified_top[(inc["method"], inc["case"])].append(
                (c["cit"].direction, measured[(inc["case"], it.kind, it.component, it.signal, it.t_start, it.t_end)]))

    def ev_lost(getter, rel):
        return {m: sum(1 for (meth, _), cs in verified_top.items() if meth == m
                       and any(direction(*getter(mm), rel) != claimed for claimed, mm in cs)) for m in METHODS}

    # A
    A = {}
    for name in VARIANTS:
        changed = [r for r in with_m if direction(*r["m"][name], 0.10) != direction(*r["m"]["orig"], 0.10)]
        maxrel, n_diff = 0.0, 0
        for r in with_m:
            for x, y in zip(r["m"]["orig"], r["m"][name]):
                if x is None or y is None:
                    d = 0.0 if x is None and y is None else math.inf
                else:
                    d = abs(x - y) / max(abs(x), 1e-9)
                maxrel = max(maxrel, d)
            n_diff += any(((x is None) != (y is None)) or (x is not None and abs(x - y) > 1e-9 * max(1, abs(x)))
                          for x, y in zip(r["m"]["orig"], r["m"][name]))
        A[name] = {"n": len(with_m), "values_differ": n_diff, "max_rel_value_diff": maxrel,
                   "direction_changed": len(changed),
                   "changed_by_kind": dict(Counter(r["kind"] for r in changed)),
                   "changed_cases": sorted({r["case"] for r in changed}),
                   "ev_ac1_lost_test": ev_lost(lambda mm, name=name: mm[name], 0.10)}
    out["A_measurement"] = A

    # B
    B = {}
    for rel in THRESHOLDS:
        changed = [r for r in with_m if direction(*r["m"]["orig"], rel) != r["claimed"]]
        B[f"{rel:.2f}"] = {"direction_test_fails": len(changed), "by_kind": dict(Counter(r["kind"] for r in changed)),
                           "ev_ac1_lost_test": ev_lost(lambda mm: mm["orig"], rel)}
    out["B_threshold"] = B

    # C
    C = {}
    for meth in METHODS + ("all",):
        sel = [r for r in rows if meth == "all" or r["method"] == meth]
        C[meth] = {k: {"citations": sum(1 for r in sel if str(r["kind"]) == k),
                       "failed": sum(1 for r in sel if str(r["kind"]) == k and not all(r["tests"].values())),
                       "failed_tests": dict(Counter(t for r in sel if str(r["kind"]) == k
                                                    for t in TESTS if not r["tests"][t]))}
                   for k in sorted({str(r["kind"]) for r in sel})}
    out["C_by_kind"] = C
    out["C_failures"] = [{"method": r["method"], "split": r["split"], "case": r["case"], "where": r["where"],
                          "rank": r["rank"], "kind": r["kind"], "signal": r["signal"], "cand": r["cand"],
                          "truth": r["truth"], "item_comp": r["item_comp"], "cited_comp": r["cited_comp"],
                          "relation": "caller" if r["caller"] else "callee" if r["callee"] else "no edge",
                          "failed": [t for t in TESTS if not r["tests"][t]]}
                         for r in rows if not all(r["tests"].values())]

    # D/E
    D = {}
    for pol in POLICIES:
        D[pol] = {}
        for meth in METHODS:
            ev = wrong = abst = approx = n = 0
            for inc in inc_rows:
                if inc["method"] != meth:
                    continue
                n += 1
                if meth in CHECKER_METHODS:
                    view, atts = None, inc["attempts"]
                    for i, a in enumerate(atts):
                        if loop_accepts(a, pol, edges):
                            view = a
                            if i > 0 and failing(atts[0], pol, edges) != failing(atts[0], "original", edges):
                                approx += 1
                            break
                    if view is None:
                        abst += 1
                        if len(atts) > 1 and failing(atts[0], pol, edges) != failing(atts[0], "original", edges):
                            approx += 1
                else:
                    view = inc["final"]
                if view is None:
                    continue
                ok = top1_verified(view, pol, edges)
                correct = view["candidates"][0]["component"] == inc["truth"]
                ev += ok and correct
                wrong += ok and not correct
            D[pol][meth] = {"n": n, "ev_ac1": ev, "verified_wrong_top1": wrong,
                            "abstained": abst if meth in CHECKER_METHODS else None,
                            "approximate_replays": approx if meth in CHECKER_METHODS else None}
    out["D_E_rules"] = D

    # F
    F = {}
    for meth in METHODS:
        f = dict.fromkeys(("n", "ac1", "ev_ac1", "partial_ev_ac1", "ac3", "ev_ac3"), 0)
        for inc in inc_rows:
            if inc["method"] != meth:
                continue
            f["n"] += 1
            v = inc["final"]
            if v is None:
                continue
            comps = [c["component"] for c in v["candidates"]]
            top_ok = comps[0] == inc["truth"]
            f["ac1"] += top_ok
            f["ac3"] += inc["truth"] in comps
            f["ev_ac1"] += top_ok and top1_verified(v, "original", edges)
            f["partial_ev_ac1"] += top_ok and any(passes(c, "original", edges) for c in v["candidates"][0]["citations"])
            if inc["truth"] in comps:
                cs = v["candidates"][comps.index(inc["truth"])]["citations"]
                f["ev_ac3"] += bool(cs) and all(passes(c, "original", edges) for c in cs)
        F[meth] = f
    out["F_ev_at_3"] = F

    # G
    def show(r):
        it, cit = r["_item"], r["_cit"]
        return {"method": r["method"], "split": r["split"], "case": r["case"], "where": r["where"],
                "candidate": r["cand"], "truth": r["truth"], "evidence_id": it.id, "tool": it.tool, "kind": it.kind,
                "component": it.component, "signal": it.signal, "window": [it.t_start, it.t_end],
                "before": it.before, "after": it.after, "item_direction": it.direction,
                "cited_component": cit.component, "cited_direction": cit.direction, "tests": r["tests"]}
    valid = next((r for r in rows if r["method"] == "full" and r["split"] == "test" and r["case"] == "re2-ob-0037"
                  and r["where"] == "final" and r["rank"] == 1 and all(r["tests"].values())), None)
    caller = next((r for r in rows if r["method"] == "react_checker" and r["case"] == "re2-ob-0037"
                   and not r["tests"]["component"] and r["caller"]), None)
    out["G_examples"] = {"valid": show(valid) if valid else None,
                         "caller_for_callee": show(caller) if caller else None}

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "review_analyses.json").write_text(json.dumps(out, indent=1, default=str))
    (RESULTS_DIR / "review_analyses.md").write_text(render(out))
    print(render(out))


def render(out: dict) -> str:
    L = ["# Review analyses (no LLM calls)", "",
         f"Checked citations (dev and test, every attempt, each counted once): {out['n_citations']}, "
         f"failed: {out['n_failed']}. " + ", ".join(f"{LABEL[m]} {v['citations']}/{v['failed']}"
                                                    for m, v in out["by_method"].items()), "",
         "## A. Direction test under other measurement code and aggregation choices (threshold 10%)", "",
         "EV-AC@1 lost: correct, verified top-1 answers on test whose citations would fail the direction test.", "",
         "| Variant | Values differ | Direction changed | Changed in cases | "
         + " | ".join(f"EV-AC@1 lost, {LABEL[m]}" for m in METHODS) + " |",
         "|---|---|---|---|" + "---|" * len(METHODS)]
    for name, a in out["A_measurement"].items():
        L.append(f"| {name} | {a['values_differ']}/{a['n']} | {a['direction_changed']} {a['changed_by_kind'] or ''} | "
                 f"{', '.join(a['changed_cases'][:6])}{' ...' if len(a['changed_cases']) > 6 else ''} | "
                 + " | ".join(str(a["ev_ac1_lost_test"][m]) for m in METHODS) + " |")
    L += ["", "## B. Direction threshold sweep (original measurement; claimed directions were made at 10%)", "",
          "| Threshold | Direction test fails | By kind | " + " | ".join(f"EV-AC@1 lost, {LABEL[m]}" for m in METHODS) + " |",
          "|---|---|---|" + "---|" * len(METHODS)]
    for rel, b in out["B_threshold"].items():
        L.append(f"| {float(rel):.0%} | {b['direction_test_fails']} | {b['by_kind'] or ''} | "
                 + " | ".join(str(b["ev_ac1_lost_test"][m]) for m in METHODS) + " |")
    L += ["", "## C. Citations by evidence kind (all four methods)", "",
          "| Kind | Citations | Failed | Failed tests |", "|---|---|---|---|"]
    for k, c in out["C_by_kind"]["all"].items():
        L.append(f"| {k} | {c['citations']} | {c['failed']} | {c['failed_tests'] or ''} |")
    L += ["", "Failed citations:", ""]
    for f in out["C_failures"]:
        L.append(f"- {f['method']} {f['split']} {f['case']} ({f['where']}, rank {f['rank']}): {f['kind']} "
                 f"{f['signal']} about {f['item_comp']} (cited as {f['cited_comp']}) for {f['cand']}, "
                 f"truth {f['truth']} [{f['relation']}]; failed {', '.join(f['failed'])}")
    L += ["", "## D/E. Test EV-AC@1 under changed checker rules", "",
          "Cells: EV-AC@1 / verified but wrong top-1 / abstained (checker methods) / approximate replays.", "",
          "| Rule | " + " | ".join(LABEL[m] for m in METHODS) + " |", "|---|" + "---|" * len(METHODS)]
    for pol, d in out["D_E_rules"].items():
        cells = []
        for m in METHODS:
            x = d[m]
            extra = "" if x["abstained"] is None else f" / {x['abstained']} / {x['approximate_replays']}"
            cells.append(f"{x['ev_ac1']}/{x['n']} / {x['verified_wrong_top1']}{extra}")
        L.append(f"| {pol} | " + " | ".join(cells) + " |")
    L += ["", "## F. EV-AC@3 and partial credit (test, final reports)", "",
          "| Method | AC@1 | EV-AC@1 | Partial EV-AC@1 (one valid top-1 citation) | AC@3 | EV-AC@3 |",
          "|---|---|---|---|---|---|"]
    for m, f in out["F_ev_at_3"].items():
        L.append(f"| {LABEL[m]} | {f['ac1']}/{f['n']} | {f['ev_ac1']} | {f['partial_ev_ac1']} | {f['ac3']} | {f['ev_ac3']} |")
    L += ["", "## G. Worked examples", "", "```json", json.dumps(out["G_examples"], indent=1, default=str), "```", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
