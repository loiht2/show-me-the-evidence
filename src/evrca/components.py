"""One spelling per component across metrics, logs and traces."""
from RCAEval.benchmark.scoring import to_service

_ALIASES = {"frontendservice": "frontend",   # traces name the frontend differently
            "redis-cart": "redis"}          # the manifest names the cart cache differently from metrics


def normalize_component(name: str) -> str:
    n = (name or "").strip().lower()
    return _ALIASES.get(n, n)


def component_of_metric(metric: str) -> str:
    """'checkoutservice_cpu' -> 'checkoutservice' (a bare service name maps to itself)."""
    return normalize_component(to_service((metric or "").strip().lower()))
