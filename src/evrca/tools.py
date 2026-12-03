"""Read-only investigation tools over one snapshot (replay mode).

Every tool returns evidence items with IDs (E1, E2, ...) that the agent can
cite, and stores the same items in the EvidenceLog for the checker. All
methods receive these same tools, so they all see identical evidence.
"""
import functools
import json
import re
from typing import Callable, Optional

from evrca.components import component_of_metric, normalize_component
from evrca.config import MANIFEST_PATH, MAX_TOOL_CHARS, TOOL_BUDGET
from evrca.graph import calls_edges
from evrca.evidence import EvidenceLog
from evrca.snapshot import Snapshot


class _Emitter:
    """Logs an item only if it fits in the tool result: the agent sees every
    issued ID, and no ID exists that the agent did not see."""

    def __init__(self, log: EvidenceLog, tool: str, header: dict):
        self.log, self.tool = log, tool
        self.out = {**header, "evidence": []}

    def add(self, **row) -> bool:
        preview = {**self.out, "evidence": self.out["evidence"] + [{"id": "E999", **row}]}
        if len(json.dumps(preview, default=str)) > MAX_TOOL_CHARS:
            self.out["truncated"] = True
            return False
        self.out["evidence"].append(self.log.add(tool=self.tool, **row).for_agent())
        return True


def _safe(fn: Callable) -> Callable:
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # a bad argument must not end the investigation
            return {"error": f"{type(e).__name__}: {e}"}
    return wrapper


def build_tools(snap: Snapshot, log: EvidenceLog, max_calls: int = TOOL_BUDGET, graph: bool = False) -> list[Callable]:
    """The four tools for one investigation; after max_calls calls they refuse (same budget for every model)."""
    w0, w1 = snap.window
    calls = {"n": 0}

    def _budget(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] > max_calls:
                return {"error": f"tool budget of {max_calls} calls is used up; give your final answer now"}
            return fn(*args, **kwargs)
        return wrapper

    def _span(start, end):
        lo = w0 if start is None else int(start)
        hi = w1 if end is None else int(end)
        if hi <= lo:
            raise ValueError("end must be after start")
        return lo, hi

    def _metric_row(name, lo, hi, **detail):
        comp = component_of_metric(name)
        before, after = snap.measure("metric", comp, name, lo, hi)
        return dict(kind="metric", component=comp, signal=name, t_start=lo, t_end=hi,
                    before=before, after=after, detail=detail)

    def scan_metric_anomalies(top_k: int = 10) -> dict:
        """Rank every metric by how far it moved after the incident time (BARO robust z-score) and return the top ones as evidence items.

        Args:
          top_k: number of metrics to return, 1 to 15.
        """
        k = max(1, min(15, int(top_k)))
        ranked = snap.tk.rank_anomalies(modality="metrics", top_k=k)["ranked"]
        em = _Emitter(log, "scan_metric_anomalies", {"window": [w0, w1]})
        for r in ranked:
            if not em.add(**_metric_row(r["name"], w0, w1, score=r["score"])):
                break
        return em.out

    def query_metrics(service: str, name: Optional[str] = None, start: Optional[int] = None,
                      end: Optional[int] = None) -> dict:
        """Metrics of one service (cpu, mem, socket, workload, latency), mean before vs after the incident time.

        Args:
          service: a service name, e.g. checkoutservice.
          name: one metric column such as checkoutservice_cpu; omit to get every metric of the service.
          start: window start, Unix seconds; default is the incident window start.
          end: window end, Unix seconds; default is the incident window end.
        """
        lo, hi = _span(start, end)
        svc = normalize_component(service)
        names = [n for n in snap.metric_names() if component_of_metric(n) == svc]
        if not names:
            return {"error": f"no metrics for service {service!r}; candidates: {', '.join(snap.candidate_services)}"}
        if name is not None:
            if name not in names:
                return {"error": f"unknown metric {name!r} for {svc}; metrics: {', '.join(names)}"}
            names = [name]
        em = _Emitter(log, "query_metrics", {"service": svc, "window": [lo, hi]})
        for n in names:
            if not em.add(**_metric_row(n, lo, hi)):
                break
        return em.out

    def get_logs(service: Optional[str] = None, pattern: Optional[str] = None, start: Optional[int] = None,
                 end: Optional[int] = None, limit: int = 10) -> dict:
        """Log lines grouped by pattern (numbers and ids masked), as lines per minute before vs after the incident time; the groups that grew most come first.

        Args:
          service: only this service's logs; omit for all services.
          pattern: only lines matching this regular expression (case-insensitive).
          start: window start, Unix seconds; default is the incident window start.
          end: window end, Unix seconds; default is the incident window end.
          limit: number of groups to return, 1 to 15.
        """
        lo, hi = _span(start, end)
        df = snap.logs()
        rows = df[(df["t"] >= lo) & (df["t"] < hi)]
        if service:
            rows = rows[rows["service"] == normalize_component(service)]
        if pattern:
            re.compile(pattern)   # raises re.error -> {"error": ...}
            rows = rows[rows["message"].str.contains(pattern, case=False, regex=True, na=False)]
        if rows.empty:
            return {"evidence": [], "note": "no matching log lines"}
        g = rows.assign(after=rows["t"] >= snap.inject_time).groupby(["service", "pattern"])["after"].agg(
            ["sum", "count"])
        g["growth"] = g["sum"] - (g["count"] - g["sum"])
        g = g.sort_values(["growth", "sum"], ascending=False).head(max(1, min(15, int(limit))))
        em = _Emitter(log, "get_logs", {"window": [lo, hi]})
        for svc, pat in g.index:
            before, after = snap.measure("log", svc, pat, lo, hi)
            if not em.add(kind="log", component=svc, signal=pat, t_start=lo, t_end=hi, before=before, after=after,
                          detail={"unit": "lines/min"}):
                break
        return em.out

    def get_traces(service: Optional[str] = None, start: Optional[int] = None, end: Optional[int] = None,
                   top_k: int = 8) -> dict:
        """Trace spans per service and operation: p90 latency (ms) and error fraction before vs after the incident time; the operations that changed most come first.

        Args:
          service: only this service's spans; omit for all services.
          start: window start, Unix seconds; default is the incident window start.
          end: window end, Unix seconds; default is the incident window end.
          top_k: number of operations to return, 1 to 15.
        """
        lo, hi = _span(start, end)
        if not snap.has("traces"):
            return {"error": "this incident has no traces"}
        df = snap.traces()
        rows = df[(df["t"] >= lo) & (df["t"] < hi)]
        if service:
            rows = rows[rows["service"] == normalize_component(service)]
        if rows.empty:
            return {"evidence": [], "note": "no spans in that window"}
        mid, keys = snap.inject_time, ["service", "operation"]
        b, a = rows[rows["t"] < mid], rows[rows["t"] >= mid]
        lat_b, lat_a = b.groupby(keys)["ms"].quantile(0.9), a.groupby(keys)["ms"].quantile(0.9)
        err_b, err_a = b.groupby(keys)["error"].mean(), a.groupby(keys)["error"].mean()

        def change(k):
            lb, la = lat_b.get(k), lat_a.get(k)
            ratio = la / max(lb, 1e-3) if lb is not None and la is not None else 0.0
            return ratio + 10 * (float(err_a.get(k, 0.0)) - float(err_b.get(k, 0.0)))

        ops = sorted(set(lat_b.index) | set(lat_a.index), key=change, reverse=True)
        em = _Emitter(log, "get_traces", {"window": [lo, hi]})
        for svc, op in ops[: max(1, min(15, int(top_k)))]:
            before, after = snap.measure("trace_latency", svc, op, lo, hi)
            if not em.add(kind="trace_latency", component=svc, signal=op, t_start=lo, t_end=hi,
                          before=before, after=after, detail={"unit": "p90 ms"}):
                break
            eb, ea = snap.measure("trace_errors", svc, op, lo, hi)
            if (eb or 0) > 0 or (ea or 0) > 0:
                if not em.add(kind="trace_errors", component=svc, signal=op, t_start=lo, t_end=hi,
                              before=eb, after=ea, detail={"unit": "error fraction"}):
                    break
        return em.out

    def get_neighbors(component: str) -> dict:
        """Services this component calls and services that call it, from the Deployment configuration (service-address environment variables), not from traces. Returns structure only, no evidence items.

        Args:
          component: a service name, e.g. frontend.
        """
        c = normalize_component(component)
        edges = {(normalize_component(a), normalize_component(b)) for a, b in calls_edges(MANIFEST_PATH)}
        return {"component": c, "calls": sorted(b for a, b in edges if a == c),
                "called_by": sorted(a for a, b in edges if b == c)}

    fns = [scan_metric_anomalies, query_metrics, get_logs, get_traces] + ([get_neighbors] if graph else [])
    return [_budget(_safe(f)) for f in fns]
