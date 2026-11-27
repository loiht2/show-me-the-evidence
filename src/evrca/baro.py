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
