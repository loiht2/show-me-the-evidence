"""Component graph from Deployment environment variables (proposal §5).

An env var whose name ends in _ADDR and whose value is "host:port" gives a
*calls* edge from the Deployment to that host. Traces are not used.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path

import yaml

from evrca.components import normalize_component


def calls_edges(manifest_path: str | Path) -> set[tuple[str, str]]:
    edges: set[tuple[str, str]] = set()
    for doc in yaml.safe_load_all(Path(manifest_path).read_text()):
        if not doc or doc.get("kind") != "Deployment":
            continue
        src = normalize_component(doc["metadata"]["name"])
        for container in doc["spec"]["template"]["spec"].get("containers", []):
            for env in container.get("env") or []:
                name, value = env.get("name", ""), env.get("value")
                if name.endswith("_ADDR") and isinstance(value, str) and ":" in value:
                    dst = normalize_component(value.split(":")[0])
                    if dst != src:
                        edges.add((src, dst))
    return edges


def hop_distance(edges: set[tuple[str, str]], src: str, dst: str) -> int | None:
    """Shortest number of *calls* edges from src to dst; None if unreachable."""
    src, dst = normalize_component(src), normalize_component(dst)
    adj: dict[str, set[str]] = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
    seen, queue = {src: 0}, deque([src])
    while queue:
        u = queue.popleft()
        if u == dst:
            return seen[u]
        for v in adj.get(u, ()):
            if v not in seen:
                seen[v] = seen[u] + 1
                queue.append(v)
    return None
