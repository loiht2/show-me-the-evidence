"""Why the call graph did not help: offline analysis of the graph and of the recorded runs (no LLM calls).

A  the static call graph from the manifest: edges, hop distance from the frontend of every
   candidate service and of the injected services
B  a trace-derived graph (parent span -> child span across services) in every incident,
   compared with the manifest graph
C  how each method investigated the 60 test incidents: tool calls, get_neighbors calls,
   where the truth ranks in the method's own anomaly scan, which service it looked at first
D  the incidents where the full agent and ReAct + checker disagree at top-1
E  failed caller items about the right service: the caller's span of the call against the
   faulty service's own span of the same operation (needs results/review_analyses.json)

Writes results/graph_analysis.{json,md}.
  .venv/bin/python scripts/graph_analysis.py
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import pandas as pd

from evrca.components import normalize_component
from evrca.config import ANSWERS_PATH, DEV_ANSWERS_PATH, MANIFEST_PATH, RESULTS_DIR, RUNS_DIR, TASKS_DIR
from evrca.evidence import direction_of
from evrca.graph import calls_edges, hop_distance
from evrca.snapshot import Snapshot

MODEL = "gemini-3.1-flash-lite"
METHODS = ("b2", "b2_cite", "react_checker", "full")
LABEL = {"b2": "ReAct (B2)", "b2_cite": "B2-cite", "react_checker": "ReAct + checker", "full": "Full agent"}
ROOT = Path(__file__).resolve().parents[1]
SERVICE_ARGS = ("service", "component")


def ids(name: str) -> list[str]:
    return (ROOT / "splits" / name).read_text().split()


def answers() -> dict[str, str]:
    out = {}
    for path in (DEV_ANSWERS_PATH, ANSWERS_PATH):
        if Path(path).exists():
            for line in Path(path).read_text().splitlines():
                if line.strip():
                    a = json.loads(line)
                    out[a["case_id"]] = normalize_component(a["service"])
    return out


def answers_full() -> dict[str, dict]:
    out = {}
    for path in (DEV_ANSWERS_PATH, ANSWERS_PATH):
        if Path(path).exists():
            for line in Path(path).read_text().splitlines():
                if line.strip():
                    a = json.loads(line)
                    out[a["case_id"]] = a
    return out


def eid(e: dict) -> int:
    return int(re.sub(r"\D", "", e["id"]) or 0)


def top1(rec: dict) -> str | None:
    rep = rec.get("report") or {}
    if rep.get("status") != "diagnosed" or not rep.get("candidates"):
        return None
    return normalize_component(rep["candidates"][0]["component"])


def trace_edges(case_dir: Path) -> tuple[Counter, set]:
    df = pd.read_csv(case_dir / "traces.csv", usecols=["spanID", "serviceName", "parentSpanID"], dtype=str)
    svc = df["serviceName"].map(normalize_component)
    by_span = dict(zip(df["spanID"], svc))
    edges: Counter = Counter()
    for s, parent in zip(svc, df["parentSpanID"]):
        p = by_span.get(parent)
        if p is not None and p != s:
            edges[(p, s)] += 1
    return edges, set(svc.unique())


def main() -> None:
    truth = answers()
    dev, test = ids("dev.txt"), ids("test.txt")
    out: dict = {}
    L = ["# Why the call graph did not help (no LLM calls)", ""]

    # A
    edges = calls_edges(MANIFEST_PATH)
    cands = json.loads((TASKS_DIR / "cases" / test[0] / "task.json").read_text())["candidate_services"]
    cands = sorted({normalize_component(c) for c in cands})
    hops = {c: hop_distance(edges, "frontend", c) for c in cands}
    injected = Counter(truth[c] for c in dev + test)
    out["A_manifest"] = {"edges": sorted(edges), "hops_from_frontend": hops,
                         "injected": {s: {"incidents": n, "hop": hops.get(s)} for s, n in injected.items()}}
    L += ["## A. Static call graph (manifest)", "",
          f"{len(edges)} calls edges. Candidate services in every brief: {len(cands)}.", "",
          "| Service | Hop from frontend | Injected incidents (dev+test) |", "|---|---|---|"]
    for c in sorted(cands, key=lambda c: (hops[c] if hops[c] is not None else 99, c)):
        L.append(f"| {c} | {hops[c]} | {injected.get(c, 0)} |")

    # B
    per_case, services_seen = {}, set()
    union: Counter = Counter()
    for cid in dev + test:
        e, s = trace_edges(TASKS_DIR / "cases" / cid)
        per_case[cid] = set(e)
        union.update(e)
        services_seen |= s
    tr = set(union)
    always = set.intersection(*per_case.values())
    out["B_traces"] = {"services_with_spans": sorted(services_seen), "edges": {f"{a}->{b}": n for (a, b), n in sorted(union.items())},
                       "edges_in_every_incident": sorted(f"{a}->{b}" for a, b in always),
                       "in_both": sorted(f"{a}->{b}" for a, b in tr & edges),
                       "manifest_only": sorted(f"{a}->{b}" for a, b in edges - tr),
                       "traces_only": sorted(f"{a}->{b}" for a, b in tr - edges)}
    B = out["B_traces"]
    L += ["", "## B. Trace-derived graph (all 90 incidents)", "",
          f"Services with spans: {', '.join(B['services_with_spans'])}.", "",
          f"Edges in traces: {len(tr)} ({len(always)} in every incident). In both graphs: {len(B['in_both'])}. "
          f"Manifest only: {', '.join(B['manifest_only']) or 'none'}. Traces only: {', '.join(B['traces_only']) or 'none'}."]

    # C
    C, recs = {}, {}
    for meth in METHODS:
        rows = []
        for cid in test:
            rec = json.loads((RUNS_DIR / meth / MODEL / f"{cid}.json").read_text())
            recs[(meth, cid)] = rec
            traj = [t for t in rec.get("trajectory", []) if t["tool"] != "set_model_response"]
            looked = [normalize_component(next(t["args"][k] for k in SERVICE_ARGS if k in t["args"]))
                      for t in traj if any(k in (t.get("args") or {}) for k in SERVICE_ARGS)]
            scan = [normalize_component(e["component"]) for e in sorted(rec.get("evidence", []), key=eid)
                    if e["tool"] == "scan_metric_anomalies" and e.get("component")]
            order = list(dict.fromkeys(scan))
            t1 = top1(rec)
            rows.append({"cid": cid, "truth": truth[cid], "top1": t1, "n_tools": len(traj),
                         "n_neighbors": sum(t["tool"] == "get_neighbors" for t in traj),
                         "first_tool": traj[0]["tool"] if traj else None,
                         "scan_rank": order.index(truth[cid]) + 1 if truth[cid] in order else None,
                         "scan_top": order[0] if order else None,
                         "first_looked": looked[0] if looked else None,
                         "n_looked": len(set(looked))})
        n = len(rows)
        C[meth] = {
            "n": n,
            "mean_tool_calls": round(mean(r["n_tools"] for r in rows), 2),
            "incidents_with_get_neighbors": sum(r["n_neighbors"] > 0 for r in rows),
            "get_neighbors_calls": sum(r["n_neighbors"] for r in rows),
            "first_tool_scan": sum(r["first_tool"] == "scan_metric_anomalies" for r in rows),
            "truth_first_in_scan": sum(r["scan_rank"] == 1 for r in rows),
            "scan_top_redis": sum(r["scan_top"] == "redis" for r in rows),
            "first_looked_is_truth": sum(r["first_looked"] == r["truth"] for r in rows),
            "top1_is_first_looked": sum(r["top1"] is not None and r["top1"] == r["first_looked"] for r in rows),
            "mean_services_looked": round(mean(r["n_looked"] for r in rows), 2),
            "ac1": sum(r["top1"] == r["truth"] for r in rows),
            "ac1_when_first_looked_is_truth": sum(r["top1"] == r["truth"] for r in rows if r["first_looked"] == r["truth"]),
            "ac1_otherwise": sum(r["top1"] == r["truth"] for r in rows if r["first_looked"] != r["truth"]),
            "rows": rows,
        }
    out["C_behaviour"] = C
    L += ["", "## C. How each method investigated (test, n = 60)", "",
          "| | " + " | ".join(LABEL[m] for m in METHODS) + " |", "|---" * (len(METHODS) + 1) + "|"]
    for key, lab in (("mean_tool_calls", "Mean tool calls"), ("incidents_with_get_neighbors", "Incidents with a get_neighbors call"),
                     ("get_neighbors_calls", "get_neighbors calls"), ("first_tool_scan", "First tool is the anomaly scan"),
                     ("truth_first_in_scan", "Faulty service first in its scan"), ("scan_top_redis", "redis first in its scan"),
                     ("first_looked_is_truth", "First service examined is the faulty one"),
                     ("top1_is_first_looked", "Top-1 is the first service examined"),
                     ("mean_services_looked", "Mean services examined"), ("ac1", "AC@1"),
                     ("ac1_when_first_looked_is_truth", "AC@1 when the first service examined is the faulty one"),
                     ("ac1_otherwise", "AC@1 otherwise")):
        L.append(f"| {lab} | " + " | ".join(str(C[m][key]) for m in METHODS) + " |")

    # D
    rc = {r["cid"]: r for r in C["react_checker"]["rows"]}
    fu = {r["cid"]: r for r in C["full"]["rows"]}
    D = []
    for cid in test:
        a, b = rc[cid], fu[cid]
        if (a["top1"] == a["truth"]) != (b["top1"] == b["truth"]):
            D.append({"cid": cid, "truth": a["truth"], "rc_top1": a["top1"], "full_top1": b["top1"],
                      "full_wins": b["top1"] == b["truth"], "full_get_neighbors": b["n_neighbors"],
                      "rc_scan_top": a["scan_top"], "full_scan_top": b["scan_top"],
                      "hop": hops.get(a["truth"])})
    out["D_discordant"] = D
    L += ["", "## D. Incidents where the full agent and ReAct + checker disagree (test)", "",
          "| Incident | Truth (hop) | ReAct + checker top-1 | Full top-1 | Full wins | Full get_neighbors calls | Scan top (RC / full) |",
          "|---|---|---|---|---|---|---|"]
    for d in D:
        L.append(f"| {d['cid']} | {d['truth']} ({d['hop']}) | {d['rc_top1']} | {d['full_top1']} | {'yes' if d['full_wins'] else 'no'} | "
                 f"{d['full_get_neighbors']} | {d['rc_scan_top']} / {d['full_scan_top']} |")

    # E
    E = []
    review = RESULTS_DIR / "review_analyses.json"
    if review.exists():
        fails = json.loads(review.read_text())["C_failures"]
        seen = set()
        for f in fails:
            if f["kind"] != "trace_latency" or f["relation"] != "caller" or f["cand"] != f["truth"]:
                continue
            key = (f["case"], f["item_comp"], f["signal"])
            if key in seen:
                continue
            seen.add(key)
            snap = Snapshot(TASKS_DIR / "cases" / f["case"])
            w0, w1 = snap.window
            tr = snap.traces()
            op = f["signal"].split("/")[-1]
            own = sorted(o for o in tr[tr["service"] == f["cand"]]["operation"].unique() if o.split("/")[-1] == op)
            cb, ca = snap.measure("trace_latency", f["item_comp"], f["signal"], w0, w1)
            row = {"case": f["case"], "fault": answers_full()[f["case"]]["fault"], "candidate": f["cand"],
                   "caller": f["item_comp"], "operation": f["signal"], "caller_p90_ms": [cb, ca],
                   "caller_direction": direction_of(cb, ca)}
            if own:
                ob, oa = snap.measure("trace_latency", f["cand"], own[0], w0, w1)
                row.update({"own_operation": own[0], "own_p90_ms": [ob, oa], "own_direction": direction_of(ob, oa)})
            E.append(row)
    out["E_caller_vs_own_span"] = E
    L += ["", "## E. Failed caller items about the faulty service: caller span vs the service's own span", "",
          "| Incident | Fault | Service | Caller | Caller p90 ms (before -> after) | Own p90 ms (before -> after) |",
          "|---|---|---|---|---|---|"]
    fmt = lambda v: "-" if v is None else f"{v:.3g}"
    for e in E:
        own = e.get("own_p90_ms")
        L.append(f"| {e['case']} | {e['fault']} | {e['candidate']} | {e['caller']} | "
                 f"{fmt(e['caller_p90_ms'][0])} -> {fmt(e['caller_p90_ms'][1])} ({e['caller_direction']}) | "
                 + (f"{fmt(own[0])} -> {fmt(own[1])} ({e['own_direction']})" if own else "no own span") + " |")

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "graph_analysis.json").write_text(json.dumps(out, indent=1, default=str))
    (RESULTS_DIR / "graph_analysis.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
