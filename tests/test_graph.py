from evrca.config import MANIFEST_PATH
from evrca.graph import calls_edges, hop_distance

EDGES = calls_edges(MANIFEST_PATH)


def test_edges_from_env_vars():
    assert ("frontend", "checkoutservice") in EDGES
    assert ("checkoutservice", "emailservice") in EDGES
    assert ("recommendationservice", "productcatalogservice") in EDGES
    assert ("cartservice", "redis") in EDGES   # redis-cart is normalised to the metric name
    assert ("emailservice", "checkoutservice") not in EDGES


def test_hop_distances_for_re2_root_causes():
    roots = ["checkoutservice", "currencyservice", "emailservice", "productcatalogservice", "recommendationservice"]
    assert {s: hop_distance(EDGES, "frontend", s) for s in roots} == {
        "checkoutservice": 1, "currencyservice": 1, "emailservice": 2,
        "productcatalogservice": 1, "recommendationservice": 1}
    assert hop_distance(EDGES, "frontend", "frontend") == 0
    assert hop_distance(EDGES, "emailservice", "frontend") is None
