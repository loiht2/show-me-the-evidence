"""One incident's saved telemetry (a blind RCAEval case directory), read-only.

The agent's tools and the checker both read evidence through measure(), so any
cited item can be re-derived from the snapshot itself.
"""
from __future__ import annotations

import re
from os.path import exists, join
from pathlib import Path

import pandas as pd
from RCAEval.agent.toolkit import CaseToolkit, mask_message

from evrca.components import component_of_metric, normalize_component
from evrca.config import LEAK_REGEX

LEAK_PATTERN = re.compile(LEAK_REGEX, re.I)


def _mean(s) -> float | None:
    s = pd.to_numeric(s, errors="coerce").dropna()
    return float(s.mean()) if len(s) else None


def _p90(s) -> float | None:
    s = pd.to_numeric(s, errors="coerce").dropna()
    return float(s.quantile(0.9)) if len(s) else None


def _frac(s) -> float | None:
    return float(s.mean()) if len(s) else None


class Snapshot:
    def __init__(self, case_dir: str | Path) -> None:
        self.case_dir = str(case_dir)
        self.tk = CaseToolkit(self.case_dir)
        task = self.tk.task
        self.case_id: str = task["case_id"]
        self.system: str = task["system"]
        self.inject_time: int = int(task["inject_time"])
        self.window: tuple[int, int] = (int(task["standard_window"]["start"]), int(task["standard_window"]["end"]))
        self.candidate_services: list[str] = [normalize_component(s) for s in task["candidate_services"]]
        self._logs: pd.DataFrame | None = None
        self._traces: pd.DataFrame | None = None

    def has(self, modality: str) -> bool:
        name = self.tk.task["files"].get(modality)
        return bool(name) and exists(join(self.case_dir, name))

    def metrics(self) -> pd.DataFrame:
        return self.tk.metrics()   # latency-50 dropped, latency-90 renamed to latency

    def metric_names(self) -> list[str]:
        return [c for c in self.metrics().columns if c != "time"]

    def logs(self) -> pd.DataFrame:
        """Columns t, service, message, pattern; injection artefacts removed."""
        if self._logs is None:
            if not self.has("logs"):
                self._logs = pd.DataFrame({"t": [], "service": [], "message": [], "pattern": []})
            else:
                df = self.tk.logs().copy()
                df = df[~df["message"].str.contains(LEAK_PATTERN, na=False)].copy()
                df["service"] = df["service"].map(normalize_component)
                df["pattern"] = df["message"].map(mask_message)
                self._logs = df
        return self._logs

    def traces(self) -> pd.DataFrame:
        """Columns t, service, operation, span, parent, ms, status, error."""
        if self._traces is None:
            if not self.has("traces"):
                self._traces = pd.DataFrame({"t": [], "service": [], "operation": [], "ms": [], "status": [],
                                             "error": []})
            else:
                df = self.tk.traces().copy()
                df["service"] = df["service"].map(normalize_component)
                status = df["status"]
                df["error"] = status.notna() & (status != 0) & ~status.between(200, 399)
                self._traces = df
        return self._traces

    def measure(self, kind: str, component: str, signal: str, t_start: int, t_end: int):
        """(before, after) for one series over [t_start, t_end), split at the alert time.

        metric -> mean; log -> lines per minute of the masked pattern;
        trace_latency -> p90 ms of the operation; trace_errors -> error fraction.
        (None, None) when the series does not exist for that component.
        """
        component = normalize_component(component)
        lo, mid, hi = int(t_start), self.inject_time, int(t_end)
        if kind == "metric":
            df = self.metrics()
            if signal == "time" or signal not in df.columns or component_of_metric(signal) != component:
                return None, None
            rows = df[(df["time"] >= lo) & (df["time"] < hi)]
            return _mean(rows[rows["time"] < mid][signal]), _mean(rows[rows["time"] >= mid][signal])
        if kind == "log":
            df = self.logs()
            sel = (df["service"] == component) & (df["pattern"] == signal)
            if not sel.any():
                return None, None
            rows = df[sel & (df["t"] >= lo) & (df["t"] < hi)]
            b_min, a_min = max(mid - lo, 0) / 60, max(hi - mid, 0) / 60
            nb, na = int((rows["t"] < mid).sum()), int((rows["t"] >= mid).sum())
            return (nb / b_min if b_min > 0 else None), (na / a_min if a_min > 0 else None)
        if kind in ("trace_latency", "trace_errors"):
            df = self.traces()
            sel = (df["service"] == component) & (df["operation"] == signal)
            if not sel.any():
                return None, None
            rows = df[sel & (df["t"] >= lo) & (df["t"] < hi)]
            b, a = rows[rows["t"] < mid], rows[rows["t"] >= mid]
            if kind == "trace_latency":
                return _p90(b["ms"]), _p90(a["ms"])
            return _frac(b["error"]), _frac(a["error"])
        raise ValueError(f"unknown evidence kind {kind!r}")

    def series_exists(self, kind: str, component: str, signal: str) -> bool:
        before, after = self.measure(kind, component, signal, *self.window)
        return not (before is None and after is None)
