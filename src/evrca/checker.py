"""The evidence checker: four tests on every cited item (proposal §5).

1 exists     a tool issued this ID in this investigation, the citation names the
             item's signal, and the series is in the snapshot
2 in_window  the cited timestamp lies in the incident window and in the item's window
3 component  the item concerns the candidate it is cited for (and is cited as such)
4 direction  the direction recomputed from the snapshot equals the claimed one
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from evrca.components import normalize_component
from evrca.evidence import EvidenceLog, direction_of
from evrca.schema import Citation, RootCauseReport
from evrca.snapshot import Snapshot

TESTS = ("exists", "in_window", "component", "direction")


@dataclass
class CitationVerdict:
    candidate: str
    evidence_id: str
    tests: dict
    reasons: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(self.tests[t] for t in TESTS)

    def to_dict(self) -> dict:
        return {**asdict(self), "passed": self.passed}


@dataclass
class ReportVerdict:
    citations: list        # every citation of every candidate
    top_citations: list    # those of the top candidate
    top1_verified: bool

    @property
    def all_passed(self) -> bool:
        return bool(self.top_citations) and all(v.passed for v in self.citations)


def check_citation(citation: Citation, candidate: str, log: EvidenceLog, snap: Snapshot) -> CitationVerdict:
    cand = normalize_component(candidate)
    tests, reasons = dict.fromkeys(TESTS, False), []
    item = log.get(citation.evidence_id)
    if item is None:
        reasons.append(f"{citation.evidence_id}: no tool returned this ID")
        return CitationVerdict(cand, citation.evidence_id, tests, reasons)

    if citation.signal.strip() != item.signal:
        reasons.append(f"{item.id}: cited signal {citation.signal!r} but the item is {item.signal!r}")
    elif not snap.series_exists(item.kind, item.component, item.signal):
        reasons.append(f"{item.id}: series not found in the snapshot")
    else:
        tests["exists"] = True

    w0, w1 = snap.window
    ts = int(citation.timestamp)
    if w0 <= ts <= w1 and item.t_start <= ts <= item.t_end:
        tests["in_window"] = True
    else:
        reasons.append(f"{item.id}: timestamp {ts} is outside the incident window {w0}-{w1} "
                       f"or the item window {item.t_start}-{item.t_end}")

    if normalize_component(item.component) == cand and normalize_component(citation.component) == cand:
        tests["component"] = True
    else:
        reasons.append(f"{item.id}: concerns {item.component}, cited as {citation.component} for {cand}")

    actual = direction_of(*snap.measure(item.kind, item.component, item.signal, item.t_start, item.t_end))
    if actual == citation.direction:
        tests["direction"] = True
    else:
        reasons.append(f"{item.id}: claimed {citation.direction}, the snapshot shows {actual}")
    return CitationVerdict(cand, item.id, tests, reasons)


def check_report(report: RootCauseReport | None, log: EvidenceLog, snap: Snapshot) -> ReportVerdict:
    if report is None or report.status != "diagnosed" or not report.candidates:
        return ReportVerdict([], [], False)
    per_rank = [[check_citation(c, cand.component, log, snap) for c in cand.citations]
                for cand in report.candidates[:3]]
    top = per_rank[0]
    return ReportVerdict([v for vs in per_rank for v in vs], top, bool(top) and all(v.passed for v in top))


def feedback_message(verdict: ReportVerdict) -> str:
    """What the in-loop checker tells the agent before its one retry."""
    lines = ["The evidence checker rejected your answer:"]
    if not verdict.top_citations:
        lines.append("- the top candidate cites no evidence")
    for v in verdict.citations:
        if not v.passed:
            lines.append(f"- {v.evidence_id} for {v.candidate}: " + "; ".join(v.reasons))
    lines.append("Investigate again if needed, then answer in the same format. Cite only items that pass all "
                 "four tests: a tool returned the id, the timestamp is inside the item's window, the item "
                 "concerns that candidate, and the direction matches the data.")
    return "\n".join(lines)
