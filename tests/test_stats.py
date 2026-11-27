from evrca.stats import mcnemar_exact, wilson


def test_wilson_known_values():
    lo, hi = wilson(15, 30)
    assert abs(lo - 0.3315) < 1e-3 and abs(hi - 0.6685) < 1e-3
    lo, hi = wilson(0, 30)
    assert lo == 0.0 and abs(hi - 0.1135) < 1e-3
    lo, hi = wilson(30, 30)
    assert hi == 1.0 and abs(lo - 0.8865) < 1e-3


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert abs(mcnemar_exact(0, 6) - 0.03125) < 1e-9
    assert mcnemar_exact(3, 3) == 1.0
    assert abs(mcnemar_exact(1, 7) - 0.0703125) < 1e-9
