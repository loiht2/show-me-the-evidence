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


def test_paired_diff_ci_properties():
    import random
    from evrca.stats import paired_diff_ci
    d, lo, hi = paired_diff_ci(b=0, c=0, a=24, d=6)
    assert d == 0 and lo <= 0 <= hi
    d, lo, hi = paired_diff_ci(b=16, c=0, a=8, d=6)
    assert abs(d - 16 / 30) < 1e-12 and lo > 0
    d, lo, hi = paired_diff_ci(b=3, c=3, a=20, d=4)
    assert lo < 0 < hi and -1 <= lo and hi <= 1
    # agreement with a paired bootstrap
    b, c, a, dd = 5, 1, 20, 4
    rows = [(1, 0)] * b + [(0, 1)] * c + [(1, 1)] * a + [(0, 0)] * dd
    rng = random.Random(0)
    boots = sorted(sum(x - y for x, y in (rng.choice(rows) for _ in rows)) / len(rows) for _ in range(20000))
    blo, bhi = boots[500], boots[19499]
    diff, lo, hi = paired_diff_ci(b=b, c=c, a=a, d=dd)
    assert abs(lo - blo) < 0.05 and abs(hi - bhi) < 0.05
