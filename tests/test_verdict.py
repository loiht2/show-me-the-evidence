import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verdict.py"
spec = importlib.util.spec_from_file_location("verdict_mod", SCRIPT)
verdict = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verdict)

FULL, RC, B2, B2C = (f"{m}/gemini-3.1-flash-lite" for m in ("full", "react_checker", "b2", "b2_cite"))


def run(flags, ev_k=None, tokens=1000.0, p95=100.0, ev=None):
    cases = [{"case_id": f"c{i}", "ac1": bool(f), "ev_ac1": bool(f if ev is None else ev[i])}
             for i, f in enumerate(flags)]
    k = sum(c["ev_ac1"] for c in cases) if ev_k is None else ev_k
    return {"summary": {"mean_tokens": tokens, "p95_wall_s": p95, "EV-AC@1": {"k": k}}, "cases": cases}


def rule(res, rid):
    return next(r for r in res["rules"] if r["id"] == rid)


def test_r2_count_met_with_ci_fields():
    full = run([1, 1, 1] + [0] * 27)
    rc = run([0, 0, 0] + [0] * 27)
    res = verdict.evaluate({FULL: full, RC: rc}, "dev")
    r2 = rule(res, "R2")
    assert r2["status"] == "met" and r2["only_a"] == 3 and r2["only_b"] == 0
    assert len(r2["ci95"]) == 2 and "p_value" in r2 and "diff" in r2


def test_r2_ci_contains_zero_says_not_detectable():
    full = run([1, 1] + [0] * 28)
    rc = run([0] * 30)
    r2 = rule(verdict.evaluate({FULL: full, RC: rc}, "dev"), "R2")
    assert r2["status"] == "met"
    assert r2["ci95"][0] <= 0 <= r2["ci95"][1]
    assert "not detectable" in r2["sentence"]


def test_ev_guard_fails_when_two_lower_on_dev():
    base = [1] * 10 + [0] * 20
    full = run(base, ev_k=8)
    rc = run(base, ev_k=10)
    res = verdict.evaluate({FULL: full, RC: rc}, "dev")
    g = {x["name"]: x for x in res["guards"]}
    assert g["EV-AC@1"]["status"] == "fail"
    full_ok = run(base, ev_k=9)
    res = verdict.evaluate({FULL: full_ok, RC: rc}, "dev")
    assert {x["name"]: x for x in res["guards"]}["EV-AC@1"]["status"] == "pass"


def test_test_rule():
    n = 60
    rc = run([0] * n)
    win = run([1] * 6 + [0] * 54)
    assert rule(verdict.evaluate({FULL: win, RC: rc}, "test"), "C2")["status"] == "supported"
    mixed_full = run([1] * 6 + [0] * 54)
    mixed_rc = run([0] * 6 + [1] * 3 + [0] * 51)
    assert rule(verdict.evaluate({FULL: mixed_full, RC: mixed_rc}, "test"), "C2")["status"] == "not supported"


def test_missing_full_is_pending():
    res = verdict.evaluate({RC: run([1] * 30), B2: run([0] * 30)}, "dev")
    assert "pending" in rule(res, "R1")["status"]
    assert "pending" in rule(res, "R2")["status"]
    assert "pending" in rule(res, "C1_b2c")["status"]      # b2_cite missing
    assert rule(res, "C1_b2")["status"] != "pending (run missing)"


def test_cli_files(tmp_path, monkeypatch):
    monkeypatch.setattr(verdict, "RESULTS_DIR", tmp_path)
    (tmp_path / "dev_baseline.json").write_text(json.dumps({RC: run([1] * 30), B2: run([0] * 30)}))
    verdict.write_verdict("dev")
    assert (tmp_path / "dev_verdict.json").exists() and (tmp_path / "dev_verdict.md").exists()


def test_empty_run_counts_as_missing():
    empty = {"summary": {"mean_tokens": None, "p95_wall_s": None, "EV-AC@1": None}, "cases": []}
    res = verdict.evaluate({RC: run([1] * 30), B2C: empty}, "dev")
    assert "pending" in rule(res, "C1_b2c")["status"]


def test_incomplete_run_is_pending_not_scored():
    full = run([1, 1])
    full["skipped"] = [{"case_id": f"c{i}", "kind": "bug"} for i in range(2, 30)]
    res = verdict.evaluate({FULL: full, RC: run([1] * 30), B2: run([1] * 30)}, "dev")
    assert rule(res, "R1")["status"].startswith("pending")
    assert rule(res, "R2")["status"].startswith("pending")
    assert res["guards"] == []
