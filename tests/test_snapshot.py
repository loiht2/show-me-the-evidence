from mini import OP, T0, W0, W1

from evrca.snapshot import Snapshot


def test_window_and_candidates(mini_case):
    s = Snapshot(mini_case)
    assert s.window == (W0, W1) and s.inject_time == T0
    assert s.candidate_services == ["checkoutservice", "frontend"]


def test_measure_metric(mini_case):
    b, a = Snapshot(mini_case).measure("metric", "checkoutservice", "checkoutservice_cpu", W0, W1)
    assert abs(b - 1.0) < 0.01 and abs(a - 3.0) < 0.01


def test_metric_of_another_component_is_missing(mini_case):
    assert Snapshot(mini_case).measure("metric", "frontend", "checkoutservice_cpu", W0, W1) == (None, None)


def test_latency_column_renamed(mini_case):
    b, a = Snapshot(mini_case).measure("metric", "frontend", "frontend_latency", W0, W1)
    assert abs(b - 100) < 0.1 and abs(a - 104) < 0.1


def test_logs_drop_injection_artefacts_and_give_rates(mini_case):
    s = Snapshot(mini_case)
    assert not s.logs()["message"].str.contains("stress-ng").any()
    assert s.measure("log", "checkoutservice", "failed to charge card <n>", W0, W1) == (0.2, 1.2)


def test_traces_normalise_frontend_and_measure(mini_case):
    s = Snapshot(mini_case)
    assert "frontend" in set(s.traces()["service"])
    assert s.measure("trace_latency", "checkoutservice", OP, W0, W1) == (10.0, 50.0)
    assert s.measure("trace_errors", "checkoutservice", OP, W0, W1) == (0.0, 0.25)


def test_series_exists(mini_case):
    s = Snapshot(mini_case)
    assert s.series_exists("metric", "checkoutservice", "checkoutservice_cpu")
    assert not s.series_exists("metric", "checkoutservice", "checkoutservice_diskio")
    assert not s.series_exists("trace_latency", "checkoutservice", "NoSuchOp")
    assert not s.series_exists("log", "checkoutservice", "never logged")
