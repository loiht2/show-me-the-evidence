import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pytest

from checker_stress import (corrupt_component, corrupt_direction, corrupt_signal, corrupt_unissued,
                            corrupt_window)
from evrca.checker import check_citation
from evrca.evidence import EvidenceLog
from evrca.schema import Citation
from evrca.snapshot import Snapshot
from evrca.tools import build_tools


@pytest.fixture
def env(mini_case):
    snap, log = Snapshot(mini_case), EvidenceLog()
    tools = {t.__name__: t for t in build_tools(snap, log)}
    tools["query_metrics"](service="checkoutservice")
    tools["query_metrics"](service="frontend")
    it = next(i for i in log.items.values() if i.signal == "checkoutservice_cpu")
    cit = Citation(evidence_id=it.id, component="checkoutservice", signal=it.signal, direction="up",
                   timestamp=snap.inject_time + 60)
    return snap, log, cit


def run(c, env):
    snap, log, _ = env
    return check_citation(c, "checkoutservice", log, snap)


def test_clean_passes(env):
    assert run(env[2], env).passed


def test_unissued(env):
    c = corrupt_unissued(env[2])
    assert c.evidence_id == "E999" and not run(c, env).tests["exists"]


def test_signal(env):
    c = corrupt_signal(env[2], env[1])
    assert c.signal != env[2].signal and not run(c, env).tests["exists"]


def test_window(env):
    c = corrupt_window(env[2], env[0])
    assert c.timestamp == env[0].window[1] + 600 and not run(c, env).tests["in_window"]


def test_component(env):
    c = corrupt_component(env[2], "checkoutservice", env[1])
    assert c.component == "frontend" and not run(c, env).tests["component"]


def test_direction(env):
    c = corrupt_direction(env[2])
    assert c.direction == "down" and not run(c, env).tests["direction"]
    assert corrupt_direction(env[2].model_copy(update={"direction": "flat"})).direction == "up"
