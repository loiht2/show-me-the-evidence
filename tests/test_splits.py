from evrca.splits import make_splits, repetition, seal

ANS = {
    f"re2-ob-{i:04d}": {"case_id": f"re2-ob-{i:04d}", "service": s, "fault": f, "source": f"{s}_{f}/{r}"}
    for i, (s, f, r) in enumerate(
        [(s, f, r) for s in ("a", "b") for f in ("cpu", "mem") for r in (1, 2, 3)], start=1)
}


def test_repetition():
    assert repetition({"source": "checkoutservice_cpu/2"}) == 2


def test_dev_is_first_repetition():
    dev, test = make_splits(ANS)
    assert len(dev) == 4 and len(test) == 8
    assert all(ANS[c]["source"].endswith("/1") for c in dev)
    assert not set(dev) & set(test)


def test_seal_is_order_free_and_label_sensitive():
    _, test = make_splits(ANS)
    h = seal(test, ANS)
    assert h == seal(list(reversed(test)), ANS)
    changed = {k: dict(v) for k, v in ANS.items()}
    changed[test[0]]["service"] = "z"
    assert seal(test, changed) != h
