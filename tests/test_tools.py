from mini import W0, W1

from evrca.evidence import EvidenceLog
from evrca.snapshot import Snapshot
from evrca.tools import build_tools


def make(mini_case):
    log = EvidenceLog()
    return {f.__name__: f for f in build_tools(Snapshot(mini_case), log)}, log


def test_tool_names(mini_case):
    t, _ = make(mini_case)
    assert set(t) == {"scan_metric_anomalies", "query_metrics", "get_logs", "get_traces"}


def test_query_metrics_service_returns_citable_items(mini_case):
    t, log = make(mini_case)
    out = t["query_metrics"](service="checkoutservice")
    assert [e["id"] for e in out["evidence"]] == ["E1", "E2"] and set(log.items) == {"E1", "E2"}
    assert {e["signal"]: e["direction"] for e in out["evidence"]} == {
        "checkoutservice_cpu": "up", "checkoutservice_mem": "flat"}


def test_query_metrics_errors_issue_no_ids(mini_case):
    t, log = make(mini_case)
    assert "error" in t["query_metrics"](service="nosuch")
    assert "error" in t["query_metrics"](service="checkoutservice", name="nosuch")
    assert "error" in t["query_metrics"](service="checkoutservice", start=W1, end=W0)
    assert not log.items


def test_get_logs_groups_and_hides_leaks(mini_case):
    t, _ = make(mini_case)
    out = t["get_logs"](service="checkoutservice")
    assert out["evidence"][0]["signal"] == "failed to charge card <n>"
    assert out["evidence"][0]["direction"] == "up"
    assert "stress" not in str(out)


def test_get_traces_latency_and_errors(mini_case):
    t, _ = make(mini_case)
    out = t["get_traces"](service="checkoutservice")
    kinds = {(e["kind"], e["direction"]) for e in out["evidence"]}
    assert ("trace_latency", "up") in kinds and ("trace_errors", "up") in kinds


def test_get_traces_all_services_uses_normalised_names(mini_case):
    t, _ = make(mini_case)
    assert "frontend" in {e["component"] for e in t["get_traces"]()["evidence"]}


def test_scan_metric_anomalies_items_are_logged(mini_case):
    t, log = make(mini_case)
    out = t["scan_metric_anomalies"](top_k=3)
    assert len(out["evidence"]) == 3
    assert all(log.get(e["id"]) is not None for e in out["evidence"])


def test_exceptions_become_errors(mini_case):
    t, _ = make(mini_case)
    assert "error" in t["get_logs"](pattern="(")   # invalid regex


def test_tool_budget_is_enforced_and_issues_no_ids(mini_case):
    log = EvidenceLog()
    t = {f.__name__: f for f in build_tools(Snapshot(mini_case), log, max_calls=2)}
    t["query_metrics"](service="checkoutservice")
    t["query_metrics"](service="frontend")
    n = len(log.items)
    out = t["get_traces"]()
    assert "budget" in out["error"] and len(log.items) == n
