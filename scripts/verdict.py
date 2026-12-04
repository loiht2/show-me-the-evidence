"""Apply the registered decision rules (prereg/2026-12-04-claims-and-decision-rules.md) mechanically.

  python scripts/verdict.py --split dev|test
reads results/<split>_baseline.json, writes results/<split>_verdict.{json,md}.
"""
import argparse
import json

from evrca.config import RESULTS_DIR
from evrca.stats import mcnemar_exact, paired_diff_ci

MODEL = "gemini-3.1-flash-lite"
FULL, RC, B2, B2C = (f"{m}/{MODEL}" for m in ("full", "react_checker", "b2", "b2_cite"))
PENDING = "pending (run missing or incomplete)"


def paired(cases_a, cases_b, attr):
    """Paired counts and statistics on the incidents both runs scored (A - B)."""
    other = {c["case_id"]: c for c in cases_b}
    both = a_only = b_only = neither = 0
    for c in cases_a:
        o = other.get(c["case_id"])
        if o is None:
            continue
        x, y = bool(c[attr]), bool(o[attr])
        both += x and y
        a_only += x and not y
        b_only += y and not x
        neither += not x and not y
    n = both + a_only + b_only + neither
    diff, lo, hi = paired_diff_ci(a_only, b_only, both, neither) if n else (float("nan"),) * 3
    return {"only_a": a_only, "only_b": b_only, "n": n, "diff": diff, "ci95": [lo, hi],
            "p_value": mcnemar_exact(a_only, b_only)}


def _stat(s):
    return (f"diff {s['diff']:+.3f}, Newcombe 95% CI [{s['ci95'][0]:.3f}, {s['ci95'][1]:.3f}], "
            f"exact McNemar p = {s['p_value']:.3f}, n = {s['n']}")


def _pending(rid, text):
    return {"id": rid, "status": PENDING, "sentence": f"{text}: {PENDING}."}


def guards(full, rc, ev_tol, wall_cap=300.0):
    fs, rs = full["summary"], rc["summary"]
    out = []
    fev, rev = (fs.get("EV-AC@1") or {}).get("k"), (rs.get("EV-AC@1") or {}).get("k")
    if fev is None or rev is None:
        out.append({"name": "EV-AC@1", "status": "pending", "detail": "EV-AC@1 missing"})
    else:
        out.append({"name": "EV-AC@1", "status": "pass" if fev >= rev - ev_tol else "fail",
                    "detail": f"full {fev} vs react_checker {rev} (tolerance {ev_tol})"})
    ft, rt = fs.get("mean_tokens"), rs.get("mean_tokens")
    if ft is None or rt is None:
        out.append({"name": "mean tokens", "status": "pending", "detail": "token counts missing"})
    else:
        out.append({"name": "mean tokens", "status": "pass" if ft <= 2 * rt else "fail",
                    "detail": f"full {ft:,.0f} vs 2 x react_checker {2 * rt:,.0f}"})
    w = fs.get("p95_wall_s")
    if w is None:
        out.append({"name": "p95 time", "status": "pending", "detail": "wall time missing"})
    else:
        out.append({"name": "p95 time", "status": "pass" if w <= wall_cap else "fail",
                    "detail": f"full {w:.1f} s (cap {wall_cap:.0f} s)"})
    return out


def c1_rules(data):
    out = []
    for rid, other, label in (("C1_b2", B2, "B2"), ("C1_b2c", B2C, "B2-cite")):
        if RC not in data or other not in data:
            out.append(_pending(rid, f"C1 (react_checker vs {label})"))
            continue
        ev = paired(data[RC]["cases"], data[other]["cases"], "ev_ac1")
        ac = paired(data[RC]["cases"], data[other]["cases"], "ac1")
        not_lowered = ac["only_a"] - ac["only_b"] >= 0
        out.append({"id": rid, "status": "reported", "ev_ac1": ev, "ac1": ac, "ac1_not_lowered": not_lowered,
                    "sentence": (f"C1 (react_checker vs {label}, EV-AC@1): react_checker right alone {ev['only_a']}, "
                                 f"{label} right alone {ev['only_b']}; {_stat(ev)}. AC@1 "
                                 f"{'not lowered' if not_lowered else 'LOWERED'} "
                                 f"(wins - losses = {ac['only_a'] - ac['only_b']:+d}).")})
    return out


def evaluate(data, split):
    # empty runs and runs with unscored incidents (missing, api or bug errors) count as missing:
    # a rule is never applied to a partial run
    data = {k: v for k, v in data.items() if isinstance(v, dict) and v.get("cases") and not v.get("skipped")}
    rules, gl = [], []
    if FULL in data and B2 in data and split == "dev":
        s = paired(data[FULL]["cases"], data[B2]["cases"], "ev_ac1")
        met = s["only_a"] - s["only_b"] >= 2
        rules.append({"id": "R1", "status": "met" if met else "not met", **s,
                      "only_a_name": "full", "only_b_name": "b2",
                      "sentence": (f"R1 (full vs B2, EV-AC@1): wins {s['only_a']}, losses {s['only_b']}, "
                                   f"net {s['only_a'] - s['only_b']:+d} (needs +2): "
                                   f"{'met' if met else 'not met'}; {_stat(s)}.")})
    elif split == "dev":
        rules.append(_pending("R1", "R1 (full vs B2, EV-AC@1)"))
    if FULL in data and RC in data:
        s = paired(data[FULL]["cases"], data[RC]["cases"], "ac1")
        net = s["only_a"] - s["only_b"]
        gl = guards(data[FULL], data[RC], 1 if split == "dev" else 2)
        if split == "dev":
            met = net >= 2
            zero = s["ci95"][0] <= 0 <= s["ci95"][1]
            tail = (" The interval contains 0: graph effect not detectable on dev." if zero else
                    " The interval excludes 0.")
            rules.append({"id": "R2", "status": "met" if met else "not met", "ci_contains_zero": zero, **s,
                          "sentence": (f"R2 (full vs react_checker, AC@1): wins {s['only_a']}, losses "
                                       f"{s['only_b']}, net {net:+d} (needs +2): "
                                       f"{'count met' if met else 'count not met'}; {_stat(s)}.{tail}")})
        else:
            ok_guards = all(g["status"] == "pass" for g in gl)
            sup = s["diff"] >= 6 / 60 - 1e-9 and s["p_value"] < 0.05 and ok_guards
            rules.append({"id": "C2", "status": "supported" if sup else "not supported", **s,
                          "guards_hold": ok_guards,
                          "sentence": (f"C2 (full vs react_checker, AC@1): wins {s['only_a']}, losses "
                                       f"{s['only_b']}; {_stat(s)}; needs diff >= 6/60, p < 0.05 and all guards "
                                       f"to hold (guards {'hold' if ok_guards else 'do not hold'}): "
                                       f"{'supported' if sup else 'not supported'}.")})
    else:
        rules.append(_pending("R2" if split == "dev" else "C2", "R2 (full vs react_checker, AC@1)"
                              if split == "dev" else "C2 (full vs react_checker, AC@1)"))
    rules += c1_rules(data)
    sentences = [r["sentence"] for r in rules]
    sentences += [f"Guard {g['name']}: {g['status']} ({g['detail']})." for g in gl]
    return {"split": split, "rules": rules, "guards": gl, "sentences": sentences}


def to_markdown(res):
    md = [f"# {res['split']} verdict (registered rules)", ""] + [f"- {s}" for s in res["sentences"]]
    md += ["", "| Rule | Status |", "|---|---|"] + [f"| {r['id']} | {r['status']} |" for r in res["rules"]]
    md += [f"| guard: {g['name']} | {g['status']} |" for g in res["guards"]]
    return "\n".join(md) + "\n"


def write_verdict(split):
    data = json.loads((RESULTS_DIR / f"{split}_baseline.json").read_text())
    res = evaluate(data, split)
    (RESULTS_DIR / f"{split}_verdict.json").write_text(json.dumps(res, indent=1))
    (RESULTS_DIR / f"{split}_verdict.md").write_text(to_markdown(res))
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    res = write_verdict(ap.parse_args().split)
    print(to_markdown(res))


if __name__ == "__main__":
    main()
