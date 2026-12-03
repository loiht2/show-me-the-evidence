import pytest
from pydantic import ValidationError

from evrca.evidence import EvidenceLog
from evrca.schema import StrictReport
from evrca.snapshot import Snapshot
from evrca.tools import build_tools


def test_strict_report_requires_a_citation_per_candidate():
    with pytest.raises(ValidationError):
        StrictReport.model_validate({"status": "diagnosed", "candidates": [{"component": "x", "citations": []}]})
    ok = {"evidence_id": "E1", "component": "x", "signal": "x_cpu", "direction": "up", "timestamp": 1}
    StrictReport.model_validate({"status": "diagnosed", "candidates": [{"component": "x", "citations": [ok]}]})
    StrictReport.model_validate({"status": "insufficient_evidence", "candidates": []})


def test_graph_tool_is_off_by_default(mini_case):
    names = {f.__name__ for f in build_tools(Snapshot(mini_case), EvidenceLog())}
    assert "get_neighbors" not in names


def test_get_neighbors_reads_the_env_var_graph_and_issues_no_ids(mini_case):
    log = EvidenceLog()
    t = {f.__name__: f for f in build_tools(Snapshot(mini_case), log, graph=True)}
    out = t["get_neighbors"](component="frontend")
    assert "checkoutservice" in out["calls"] and out["called_by"] == ["loadgenerator"]
    assert t["get_neighbors"](component="emailservice")["called_by"] == ["checkoutservice"]
    assert "redis" in t["get_neighbors"](component="cartservice")["calls"]
    assert not log.items


def test_method_table():
    from evrca.runner import METHODS
    assert set(METHODS) == {"b2", "b2_cite", "react_checker", "full"}
    assert METHODS["full"].graph and METHODS["full"].checker
    assert not METHODS["b2_cite"].checker and METHODS["b2_cite"].schema is StrictReport
