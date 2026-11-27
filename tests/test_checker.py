from mini import T0, W1

from evrca.checker import check_citation, check_report, feedback_message
from evrca.evidence import EvidenceLog
from evrca.schema import Candidate, Citation, RootCauseReport
from evrca.snapshot import Snapshot
from evrca.tools import build_tools


def setup(mini_case):
    snap, log = Snapshot(mini_case), EvidenceLog()
    t = {f.__name__: f for f in build_tools(snap, log)}
    t["query_metrics"](service="checkoutservice")   # E1 cpu up, E2 mem flat
    t["query_metrics"](service="frontend")          # E3 frontend_cpu down, E4 frontend_latency flat
    return snap, log


def cite(eid, comp, sig, d, ts=T0 + 60):
    return Citation(evidence_id=eid, component=comp, signal=sig, direction=d, timestamp=ts)


def test_true_citation_passes_all_four(mini_case):
    snap, log = setup(mini_case)
    v = check_citation(cite("E1", "checkoutservice", "checkoutservice_cpu", "up"), "checkoutservice", log, snap)
    assert v.tests == {"exists": True, "in_window": True, "component": True, "direction": True} and v.passed


def test_unissued_id_fails_everything(mini_case):
    snap, log = setup(mini_case)
    v = check_citation(cite("E99", "checkoutservice", "checkoutservice_cpu", "up"), "checkoutservice", log, snap)
    assert v.tests == dict.fromkeys(("exists", "in_window", "component", "direction"), False)


def test_signal_mismatch_fails_exists(mini_case):
    snap, log = setup(mini_case)
    v = check_citation(cite("E1", "checkoutservice", "checkoutservice_mem", "up"), "checkoutservice", log, snap)
    assert not v.tests["exists"] and v.tests["component"]


def test_timestamp_outside_window_fails_in_window(mini_case):
    snap, log = setup(mini_case)
    v = check_citation(cite("E1", "checkoutservice", "checkoutservice_cpu", "up", ts=W1 + 3600),
                       "checkoutservice", log, snap)
    assert v.tests["exists"] and not v.tests["in_window"]


def test_other_components_item_fails_component(mini_case):
    snap, log = setup(mini_case)
    v = check_citation(cite("E3", "frontend", "frontend_cpu", "down"), "checkoutservice", log, snap)
    assert not v.tests["component"] and v.tests["direction"]


def test_flipped_direction_fails_direction(mini_case):
    snap, log = setup(mini_case)
    v = check_citation(cite("E1", "checkoutservice", "checkoutservice_cpu", "down"), "checkoutservice", log, snap)
    assert not v.tests["direction"] and v.tests["exists"]


def test_flat_claim_on_flat_series_passes(mini_case):
    snap, log = setup(mini_case)
    assert check_citation(cite("E2", "checkoutservice", "checkoutservice_mem", "flat"),
                          "checkoutservice", log, snap).passed


def report(*cands, status="diagnosed"):
    return RootCauseReport(status=status, candidates=list(cands), summary="")


def test_report_verified_only_if_top_cites_and_all_top_citations_pass(mini_case):
    snap, log = setup(mini_case)
    good = Candidate(component="checkoutservice",
                     citations=[cite("E1", "checkoutservice", "checkoutservice_cpu", "up")])
    bad = Candidate(component="checkoutservice",
                    citations=[cite("E1", "checkoutservice", "checkoutservice_cpu", "down")])
    bare = Candidate(component="checkoutservice", citations=[])
    assert check_report(report(good), log, snap).top1_verified
    assert not check_report(report(bad), log, snap).top1_verified
    assert not check_report(report(bare), log, snap).top1_verified
    assert not check_report(report(status="insufficient_evidence"), log, snap).top1_verified
    assert not check_report(None, log, snap).top1_verified


def test_all_passed_covers_every_candidate_and_feedback_names_failures(mini_case):
    snap, log = setup(mini_case)
    good = Candidate(component="checkoutservice",
                     citations=[cite("E1", "checkoutservice", "checkoutservice_cpu", "up")])
    wrong_second = Candidate(component="frontend", citations=[cite("E9", "frontend", "frontend_cpu", "down")])
    v = check_report(report(good, wrong_second), log, snap)
    assert v.top1_verified and not v.all_passed
    assert "E9" in feedback_message(v)
