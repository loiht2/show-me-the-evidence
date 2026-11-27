import math

import pytest

from evrca.evidence import EvidenceLog, direction_of


def test_direction_rule():
    assert direction_of(1.0, 1.2) == "up"
    assert direction_of(1.0, 1.05) == "flat"
    assert direction_of(1.0, 0.8) == "down"
    assert direction_of(0.0, 0.0) == "flat"
    assert direction_of(0.0, 3.0) == "up"
    assert direction_of(-2.0, -1.0) == "up"
    assert direction_of(None, 1.0) == "unknown"
    assert direction_of(1.0, math.nan) == "unknown"


def test_log_issues_sequential_ids_and_round_trips():
    log = EvidenceLog()
    a = log.add(tool="t", kind="metric", component="x", signal="x_cpu", t_start=0, t_end=10, before=1, after=2)
    b = log.add(tool="t", kind="log", component="x", signal="p", t_start=0, t_end=10, before=None, after=2)
    assert (a.id, b.id) == ("E1", "E2")
    assert a.direction == "up" and b.direction == "unknown"
    assert log.get(" e1 ") is a
    again = EvidenceLog.from_list(log.to_list())
    assert again.get("E2").signal == "p" and again.get("E2").before is None


def test_nan_is_stored_as_none():
    item = EvidenceLog().add(tool="t", kind="metric", component="x", signal="x_cpu",
                             t_start=0, t_end=1, before=math.nan, after=1.0)
    assert item.before is None and item.direction == "unknown"


def test_unknown_kind_rejected():
    with pytest.raises(ValueError):
        EvidenceLog().add(tool="t", kind="bogus", component="x", signal="s", t_start=0, t_end=1, before=0, after=0)
