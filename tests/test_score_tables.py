import importlib.util
from pathlib import Path

from evrca.scorer import score_case

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "score.py"
spec = importlib.util.spec_from_file_location("score_mod", SCRIPT)
score = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)

ANS = {"service": "cartservice", "fault": "cpu"}


def mk(flags, ev=None):
    """flags: list of ac1 booleans -> CaseScore list; ev: optional ev_ac1 booleans."""
    out = []
    for i, ok in enumerate(flags):
        s = score_case(f"c{i}", ["cartservice" if ok else "frontend"], ANS, 1, cites=False)
        s.ev_ac1 = None if ev is None else ev[i]
        out.append(s)
    return out


def test_classify_runs():
    names = ["baro/baro", "b2/gemini-3.1-flash-lite", "b2/gemini-3.1-flash-lite__r1",
             "b2/hosted_vllm_qwen3-8b", "full/gemini-3.1-flash-lite"]
    main, appendix, repeats = score.classify_runs(names)
    assert main == ["baro/baro", "b2/gemini-3.1-flash-lite", "full/gemini-3.1-flash-lite"]
    assert appendix == ["b2/hosted_vllm_qwen3-8b"]
    assert repeats == ["b2/gemini-3.1-flash-lite__r1"]


def test_pair_lines_counts():
    rc, b2 = "react_checker/gemini-3.1-flash-lite", "b2/gemini-3.1-flash-lite"
    scores = {rc: mk([1, 1, 1, 0, 0, 0], ev=[1, 1, 1, 0, 0, 0]), b2: mk([1, 0, 0, 1, 0, 0], ev=[1, 0, 0, 1, 0, 0])}
    lines = score.pair_lines(scores)
    assert len(lines) == 2                          # ac1 and ev_ac1 for the one existing pair
    assert all("Newcombe" in ln and "react_checker vs b2" in ln for ln in lines)
    assert "only react_checker right / only b2 right = 2/1" in lines[0]
    assert "n = 6" in lines[0]
    recs = score.pair_records(scores)
    assert recs[0]["attr"] == "ac1" and recs[0]["a_only"] == 2 and recs[0]["b_only"] == 1


def test_pairs_skip_missing_and_appendix_note():
    assert score.pair_lines({"baro/baro": mk([1, 0])}) == []
    out = {"b2/hosted_vllm_qwen3-8b": {"summary": {
        "p95_wall_s": None, "mean_tokens": None, "AC@1": None, "EV-AC@1": None,
        "AC@3": {"rate": 0.0}, "abstain": {"k": 26}}, "skipped": []}}
    row = score.table_rows(["b2/hosted_vllm_qwen3-8b"], out)[0]
    assert "harness failure: 26/30 unparseable answers" in row
