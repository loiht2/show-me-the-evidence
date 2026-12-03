from evrca.checker import CitationVerdict, ReportVerdict
from evrca.scorer import compare, dedupe, score_case, slice_by, summarize

A = {"service": "checkoutservice", "fault": "cpu"}


def verdict(passed: bool) -> ReportVerdict:
    tests = dict.fromkeys(("exists", "in_window", "component", "direction"), True)
    if not passed:
        tests["direction"] = False
    cv = CitationVerdict("checkoutservice", "E1", tests, [])
    return ReportVerdict(citations=[cv], top_citations=[cv], top1_verified=passed)


def test_dedupe_maps_metrics_to_services():
    assert dedupe(["checkoutservice_cpu", "checkoutservice_mem", "frontend_latency", "Frontend"]) == [
        "checkoutservice", "frontend"]


def test_score_case_plain_and_verified():
    s = score_case("c1", ["checkoutservice", "frontend"], A, 1, verdict=verdict(True))
    assert s.ac1 and s.ac3 and s.ev_ac1 and (s.n_citations, s.n_citations_passed) == (1, 1)
    s = score_case("c1", ["checkoutservice"], A, 1, verdict=verdict(False))
    assert s.ac1 and not s.ev_ac1 and s.failed_tests["direction"] == 1
    s = score_case("c1", ["frontend", "x", "checkoutservice"], A, 1, verdict=verdict(True))
    assert not s.ac1 and s.ac3 and not s.ev_ac1


def test_abstention_scores_zero():
    s = score_case("c1", [], A, 1, verdict=None, abstained=True)
    assert not s.ac1 and not s.ac3 and s.ev_ac1 is False and s.abstained


def test_baro_has_no_ev():
    s = score_case("c1", ["checkoutservice_cpu"], A, 1, cites=False)
    assert s.ac1 and s.ev_ac1 is None


def test_summarize_and_compare():
    xs = [score_case(f"c{i}", ["checkoutservice"] if i < 3 else ["frontend"], A, 1, verdict=verdict(i < 2))
          for i in range(4)]
    out = summarize(xs)
    assert out["n"] == 4 and out["AC@1"]["k"] == 3 and out["EV-AC@1"]["k"] == 2
    ys = [score_case(f"c{i}", ["frontend"], A, 1, cites=False) for i in range(4)]
    assert summarize(ys)["EV-AC@1"] is None
    c = compare(xs, ys)
    assert (c["a_only"], c["b_only"], c["n"], c["p_value"]) == (3, 0, 4, 0.25)
    assert abs(c["diff"] - 0.75) < 1e-12 and c["ci95"][0] < c["diff"] < c["ci95"][1]
    assert set(slice_by(xs, "fault")) == {"cpu"}
