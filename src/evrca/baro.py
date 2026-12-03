"""BARO (Pham et al., FSE 2024) through RCAEval: the dataset's reference
statistical method, our non-LLM baseline on RE2 (K8sGPT has no input there)."""
import time

from RCAEval.agent.toolkit import CaseToolkit


def baro_case(case_dir) -> dict:
    t0 = time.time()
    tk = CaseToolkit(str(case_dir))
    ranked = tk.rank_anomalies(modality="metrics", top_k=100)["ranked"]
    return {"case_id": tk.task["case_id"], "method": "baro", "model": "baro",
            "ranks": [r["name"] for r in ranked], "report": None, "evidence": [],
            "usage": {"wall_s": round(time.time() - t0, 2)}, "error": None}


def mmbaro_case(case_dir) -> dict:
    """Multi-source BARO (metrics + log template counts + trace error/latency series),
    windowed exactly as RCAEval's main.py does: +-10 min of metrics, +-40 rows of 15 s series."""
    import pandas as pd
    from os.path import exists, join

    from RCAEval.e2e.baro import mmbaro

    t0 = time.time()
    tk = CaseToolkit(str(case_dir))
    inject = int(tk.inject_time)
    metric = tk.standard_metrics()

    def window(name, rows=40):
        path = join(str(case_dir), name)
        if not exists(path):
            return pd.DataFrame()
        df = pd.read_csv(path)
        return pd.concat([df[df["time"] < inject].tail(rows), df[df["time"] >= inject].head(rows)], ignore_index=True)

    data = {"metric": metric.copy(deep=True), "logts": window("logts.csv"),
            "tracets_err": window("tracets_err.csv"), "tracets_lat": window("tracets_lat.csv")}
    out = mmbaro(data, inject, dataset=tk.task["dataset"], anomalies=None, dk_select_useful=False, sli=None)
    return {"case_id": tk.task["case_id"], "method": "mmbaro", "model": "mmbaro",
            "ranks": list(out["ranks"]), "report": None, "evidence": [],
            "usage": {"wall_s": round(time.time() - t0, 2)}, "error": None}
