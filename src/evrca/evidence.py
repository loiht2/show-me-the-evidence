"""Evidence items: what a tool observed, under an ID the agent can cite."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

from evrca.config import REL_CHANGE

KINDS = ("metric", "log", "trace_latency", "trace_errors")


def direction_of(before: float | None, after: float | None, rel: float = REL_CHANGE) -> str:
    """'up', 'down' or 'flat'; 'unknown' when a side has no data.

    The single rule used by the tools (to describe evidence) and by the checker
    (to re-test it), so both agree on what "up" means.
    """
    if before is None or after is None or math.isnan(before) or math.isnan(after):
        return "unknown"
    if abs(before) < 1e-9:
        if after > 1e-9:
            return "up"
        if after < -1e-9:
            return "down"
        return "flat"
    change = (after - before) / abs(before)
    if change >= rel:
        return "up"
    if change <= -rel:
        return "down"
    return "flat"


def _num(x) -> float | None:
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) else x


@dataclass
class EvidenceItem:
    id: str
    tool: str
    kind: str
    component: str
    signal: str
    t_start: int
    t_end: int
    before: float | None
    after: float | None
    direction: str
    detail: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    def for_agent(self) -> dict:
        """The compact view shown to the LLM."""
        out = {"id": self.id, "component": self.component, "signal": self.signal, "kind": self.kind,
               "window": [self.t_start, self.t_end],
               "before": None if self.before is None else round(self.before, 4),
               "after": None if self.after is None else round(self.after, 4),
               "direction": self.direction}
        out.update(self.detail)
        return out


class EvidenceLog:
    """Every item any tool returned in one investigation, keyed E1, E2, ..."""

    def __init__(self) -> None:
        self.items: dict[str, EvidenceItem] = {}

    def add(self, *, tool, kind, component, signal, t_start, t_end, before, after, detail=None) -> EvidenceItem:
        if kind not in KINDS:
            raise ValueError(f"unknown evidence kind {kind!r}")
        before, after = _num(before), _num(after)
        item = EvidenceItem(id=f"E{len(self.items) + 1}", tool=tool, kind=kind, component=component,
                            signal=signal, t_start=int(t_start), t_end=int(t_end), before=before, after=after,
                            direction=direction_of(before, after), detail=dict(detail or {}))
        self.items[item.id] = item
        return item

    def get(self, evidence_id: str) -> EvidenceItem | None:
        return self.items.get((evidence_id or "").strip().upper())

    def to_list(self) -> list[dict]:
        return [i.to_dict() for i in self.items.values()]

    @classmethod
    def from_list(cls, rows: list[dict]) -> "EvidenceLog":
        log = cls()
        for row in rows:
            item = EvidenceItem(**row)
            log.items[item.id] = item
        return log
