"""Per-incident scores and the summary table (proposal §7).

EV-AC@1: the top candidate is the injected service, it cites at least one item,
and every item it cites passes the checker's four tests. The scorer runs the
checker afterwards with the labels; the agent never sees labels.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from evrca.checker import TESTS
from evrca.components import component_of_metric, normalize_component
from evrca.stats import mcnemar_exact, paired_diff_ci, wilson


@dataclass
class CaseScore:
    case_id: str
    answer: str
    fault: str
    hop: int | None
    top: list
    ac1: bool
    ac3: bool
    ev_ac1: bool | None        # None: the method cites nothing (BARO)
    abstained: bool
    n_citations: int
    n_citations_passed: int
    failed_tests: dict
    wall_s: float | None
    input_tokens: int | None
    output_tokens: int | None
    tool_calls: int | None

    def to_dict(self) -> dict:
        return asdict(self)


def dedupe(ranks) -> list[str]:
    """Service-level ranking: each entry's service, first occurrence kept."""
    out: list[str] = []
    for r in ranks:
        c = component_of_metric(r)
        if c and c not in out:
            out.append(c)
    return out


def score_case(case_id, ranks, answer, hop, verdict=None, usage=None, cites=True, abstained=False) -> CaseScore:
    top = dedupe(ranks)
    truth = normalize_component(answer["service"])
    ac1 = bool(top) and top[0] == truth
    ac3 = truth in top[:3]
    if cites:
        cvs = verdict.citations if verdict is not None else []
        ev = bool(ac1 and verdict is not None and verdict.top1_verified)
        n, passed = len(cvs), sum(v.passed for v in cvs)
        failed = {t: sum(not v.tests[t] for v in cvs) for t in TESTS}
    else:
        ev, n, passed, failed = None, 0, 0, dict.fromkeys(TESTS, 0)
    u = usage or {}
    return CaseScore(case_id=case_id, answer=truth, fault=answer["fault"], hop=hop, top=top[:3], ac1=ac1, ac3=ac3,
                     ev_ac1=ev, abstained=abstained, n_citations=n, n_citations_passed=passed,
                     failed_tests=failed, wall_s=u.get("wall_s"), input_tokens=u.get("input_tokens"),
                     output_tokens=u.get("output_tokens"), tool_calls=u.get("tool_calls"))


def _rate(flags) -> dict:
    k, n = sum(bool(f) for f in flags), len(flags)
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": (k / n) if n else float("nan"), "ci95": [lo, hi]}


def summarize(scores: list[CaseScore]) -> dict:
    ev = [s.ev_ac1 for s in scores]
    walls = [s.wall_s for s in scores if s.wall_s is not None]
    toks = [(s.input_tokens or 0) + (s.output_tokens or 0) for s in scores if s.input_tokens is not None]
    calls = [s.tool_calls for s in scores if s.tool_calls is not None]
    return {
        "n": len(scores),
        "AC@1": _rate([s.ac1 for s in scores]),
        "AC@3": _rate([s.ac3 for s in scores]),
        "EV-AC@1": None if any(e is None for e in ev) else _rate(ev),
        "abstain": _rate([s.abstained for s in scores]),
        "p95_wall_s": float(np.percentile(walls, 95)) if walls else None,
        "mean_tokens": float(np.mean(toks)) if toks else None,
        "mean_tool_calls": float(np.mean(calls)) if calls else None,
        "citations": {"n": sum(s.n_citations for s in scores),
                      "passed": sum(s.n_citations_passed for s in scores),
                      "failed_by_test": {t: sum(s.failed_tests.get(t, 0) for s in scores) for t in TESTS}},
    }


def compare(a: list[CaseScore], b: list[CaseScore], attr: str = "ac1") -> dict:
    """Paired comparison on the incidents both methods scored: exact McNemar and
    Newcombe's 95% interval for the difference (A - B)."""
    other = {s.case_id: s for s in b}
    both = a_only = b_only = neither = 0
    for s in a:
        o = other.get(s.case_id)
        if o is None:
            continue
        x, y = bool(getattr(s, attr)), bool(getattr(o, attr))
        both += x and y
        a_only += x and not y
        b_only += y and not x
        neither += not x and not y
    n = both + a_only + b_only + neither
    diff, lo, hi = paired_diff_ci(a_only, b_only, both, neither) if n else (float("nan"),) * 3
    return {"a_only": a_only, "b_only": b_only, "n": n, "p_value": mcnemar_exact(a_only, b_only),
            "diff": diff, "ci95": [lo, hi]}


def slice_by(scores: list[CaseScore], key: str) -> dict[str, dict]:
    groups: dict[str, list[CaseScore]] = {}
    for s in scores:
        groups.setdefault(str(getattr(s, key)), []).append(s)
    return {k: summarize(v) for k, v in sorted(groups.items())}
