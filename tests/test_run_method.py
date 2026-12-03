import importlib.util
from pathlib import Path

import pytest

from evrca.config import RUNS_DIR

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_method.py"


def load():
    spec = importlib.util.spec_from_file_location("run_method_mod", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_out_dir_tags():
    m = load()
    assert m.out_dir("baro", "x/y", None) == RUNS_DIR / "baro" / "baro"
    assert m.out_dir("mmbaro", "x", None) == RUNS_DIR / "mmbaro" / "mmbaro"
    assert m.out_dir("b2", "hosted_vllm/qwen3-8b", None) == RUNS_DIR / "b2" / "hosted_vllm_qwen3-8b"
    assert m.out_dir("b2", "gemini-3.1-flash-lite", 2) == RUNS_DIR / "b2" / "gemini-3.1-flash-lite__r2"
    assert m.out_dir("baro", "m", 1) == RUNS_DIR / "baro" / "baro__r1"


def test_repeat_refused_on_test(monkeypatch):
    m = load()
    monkeypatch.setattr("sys.argv", ["run_method.py", "--method", "b2", "--split", "test", "--repeat", "1"])
    with pytest.raises(SystemExit) as e:
        m.main()
    assert "repeat" in str(e.value)
