"""A tiny blind case: at T0 checkoutservice CPU triples, its PlaceOrder spans
slow from 10 to 50 ms and a quarter fail, and its card-failure logs grow;
the frontend CPU halves and its latency moves only 4% (flat)."""
import json

import numpy as np
import pandas as pd

T0 = 1_705_354_566
W0, W1 = T0 - 600, T0 + 600
OP = "hipstershop.CheckoutService/PlaceOrder"


def build_mini_case(d):
    d.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    t = np.arange(W0, W1)
    after = t >= T0

    def noise():
        return rng.normal(0, 0.01, len(t))

    pd.DataFrame({
        "time": t,
        "checkoutservice_cpu": np.where(after, 3.0, 1.0) + noise(),
        "checkoutservice_mem": 5.0 + noise(),
        "frontend_cpu": np.where(after, 0.5, 1.0) + noise(),
        "frontend_latency-50": 50.0 + noise(),
        "frontend_latency-90": np.where(after, 104.0, 100.0) + noise(),
    }).to_csv(d / "metrics.csv", index=False)

    logs = [(s, "frontend", "request started") for s in range(W0, W1, 10)]
    logs += [(s, "checkoutservice", "failed to charge card 4242") for s in (T0 - 500, T0 - 100)]
    logs += [(s, "checkoutservice", "failed to charge card 4242") for s in range(T0, T0 + 120, 10)]
    logs.append((T0 + 5, "checkoutservice", "stress-ng: info: dispatching hogs: 1 cpu"))
    pd.DataFrame(logs, columns=["timestamp", "container_name", "message"]).to_csv(d / "logs.csv", index=False)

    spans = []
    for i, s in enumerate(range(W0, W1, 5)):
        late = s >= T0
        spans.append({"startTime": s * 1_000_000, "serviceName": "checkoutservice", "operationName": OP,
                      "spanID": f"c{i}", "parentSpanID": f"f{i}", "duration": 50_000 if late else 10_000,
                      "statusCode": 2 if (late and i % 4 == 0) else 0})
        spans.append({"startTime": s * 1_000_000, "serviceName": "frontendservice", "operationName": "HTTP GET /",
                      "spanID": f"f{i}", "parentSpanID": "", "duration": 20_000, "statusCode": 0})
    pd.DataFrame(spans).to_csv(d / "traces.csv", index=False)

    task = {"schema_version": 1, "case_id": "mini-0001", "dataset": "re2-ob", "system": "Online Boutique",
            "inject_time": T0, "standard_window": {"start": W0, "end": W1},
            "files": {"metrics": "metrics.csv", "logs": "logs.csv", "traces": "traces.csv"},
            "candidate_services": ["checkoutservice", "frontend"],
            "candidate_indicators": ["checkoutservice_cpu", "checkoutservice_mem", "frontend_cpu",
                                     "frontend_latency"],
            "answer_format": "ranks"}
    (d / "task.json").write_text(json.dumps(task))
    return d
