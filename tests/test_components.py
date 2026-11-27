from evrca.components import component_of_metric, normalize_component


def test_normalize_component():
    assert normalize_component(" FrontendService ") == "frontend"
    assert normalize_component("checkoutservice") == "checkoutservice"


def test_component_of_metric():
    assert component_of_metric("checkoutservice_latency") == "checkoutservice"
    assert component_of_metric("frontend-external_cpu") == "frontend-external"
    assert component_of_metric("Frontend") == "frontend"
