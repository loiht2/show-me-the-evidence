"""Score every run under runs/ on a split; write results/<split>_baseline.{json,md}."""
import argparse
import json

from evrca.checker import check_report
from evrca.config import (ALERT_SERVICE, ANSWERS_PATH, MANIFEST_PATH, RESULTS_DIR, RUNS_DIR, SPLITS_DIR,
                          TASKS_DIR)
from evrca.evidence import EvidenceLog
from evrca.graph import calls_edges, hop_distance
from evrca.runner_parse import parse_report
from evrca.scorer import compare, score_case, slice_by, summarize
from evrca.snapshot import Snapshot
from evrca.splits import load_answers


def score_run(run_dir, ids, answers, edges):
    scores, skipped = [], []
    for cid in ids:
        p = run_dir / f"{cid}.json"
        if not p.exists():
            skipped.append({"case_id": cid, "kind": "missing"})
            continue
        rec = json.loads(p.read_text())
        err = rec.get("error")
        if err and err["kind"] in ("api", "bug"):      # never scored as a diagnosis
            skipped.append({"case_id": cid, "kind": err["kind"]})
            continue
        a = answers[cid]
        hop = hop_distance(edges, ALERT_SERVICE, a["service"])
        if rec["method"] in ("baro", "mmbaro"):
            scores.append(score_case(cid, rec["ranks"], a, hop, usage=rec.get("usage"), cites=False))
            continue
        report = parse_report(rec.get("report"))
        verdict = None
        if report is not None:
            verdict = check_report(report, EvidenceLog.from_list(rec["evidence"]), Snapshot(TASKS_DIR / "cases" / cid))
        diagnosed = report is not None and report.status == "diagnosed" and bool(report.candidates)
        ranks = [c.component for c in report.candidates] if diagnosed else []
        scores.append(score_case(cid, ranks, a, hop, verdict=verdict, usage=rec.get("usage"),
                                 abstained=not diagnosed))
    return scores, skipped


def fmt(r):
    if r is None:
        return "n/a"
    return f"{r['rate']:.2f} ({r['k']}/{r['n']}) [{r['ci95'][0]:.2f}, {r['ci95'][1]:.2f}]"


MODEL = "gemini-3.1-flash-lite"
MAIN = ["baro/baro", "mmbaro/mmbaro", f"b2/{MODEL}", f"b2_cite/{MODEL}", f"react_checker/{MODEL}",
        f"full/{MODEL}"]
PAIRS = [("react_checker", "b2"), ("react_checker", "b2_cite"), ("full", "react_checker"), ("full", "b2")]
APPENDIX_NOTES = {"b2/hosted_vllm_qwen3-8b": "harness failure: 26/30 unparseable answers"}
ATTRS = (("ac1", "AC@1"), ("ev_ac1", "EV-AC@1"))


def classify_runs(names):
    """(main, appendix, repeats): repeats carry '__r' in the tag; main keeps the MAIN order."""
    names = list(names)
    repeats = [n for n in names if "__r" in n.split("/", 1)[-1]]
    main = [n for n in MAIN if n in names and n not in repeats]
    appendix = [n for n in names if n not in main and n not in repeats]
    return main, appendix, repeats


def pair_records(all_scores):
    recs = []
    for a, b in PAIRS:
        na, nb = f"{a}/{MODEL}", f"{b}/{MODEL}"
        if na not in all_scores or nb not in all_scores:
            continue
        for attr, _ in ATTRS:
            c = compare(all_scores[na], all_scores[nb], attr)
            recs.append({"a": a, "b": b, "attr": attr, **c})
    return recs


def pair_line(r):
    label = dict(ATTRS)[r["attr"]]
    lo, hi = r["ci95"]
    return (f"{r['a']} vs {r['b']} ({label}): diff {r['diff']:+.2f}, Newcombe 95% CI [{lo:.2f}, {hi:.2f}], "
            f"exact McNemar p = {r['p_value']:.3f}, only {r['a']} right / only {r['b']} right = "
            f"{r['a_only']}/{r['b_only']}, n = {r['n']}")


def pair_lines(all_scores):
    return [pair_line(r) for r in pair_records(all_scores)]


def table_rows(names, out):
    rows = []
    for name in names:
        s, r = out[name]["summary"], out[name]
        p95 = "—" if s["p95_wall_s"] is None else f"{s['p95_wall_s']:.1f}"
        tok = "—" if s["mean_tokens"] is None else f"{s['mean_tokens']:,.0f}"
        note = APPENDIX_NOTES.get(name)
        label = f"{name} ({note})" if note else name
        rows.append(f"| {label} | {fmt(s['AC@1'])} | {fmt(s['EV-AC@1'])} | {s['AC@3']['rate']:.2f} | "
                    f"{s['abstain']['k']} | {p95} | {tok} | {len(r['skipped'])} |")
    return rows


HEADER = ["| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |",
          "|---|---|---|---|---|---|---|---|"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    args = ap.parse_args()
    ids = (SPLITS_DIR / f"{args.split}.txt").read_text().split()
    answers, edges = load_answers(ANSWERS_PATH), calls_edges(MANIFEST_PATH)
    runs = {f"{d.parent.name}/{d.name}": d for d in sorted(RUNS_DIR.glob("*/*")) if d.is_dir()}
    main_names, appendix_names, _ = classify_runs(runs)
    out, all_scores = {}, {}
    for name in main_names + appendix_names:
        scores, skipped = score_run(runs[name], ids, answers, edges)
        if not scores and all(k["kind"] == "missing" for k in skipped):
            continue                                    # run directory exists but nothing has been written yet
        all_scores[name] = scores
        out[name] = {"summary": summarize(scores), "skipped": skipped,
                     "by_fault": slice_by(scores, "fault"), "by_hop": slice_by(scores, "hop"),
                     "cases": [s.to_dict() for s in scores]}
    main_names = [n for n in main_names if n in out]
    appendix_names = [n for n in appendix_names if n in out]
    if "baro/baro" in all_scores:
        for name, scores in all_scores.items():
            if name != "baro/baro":
                out[name]["vs_baro_ac1"] = compare(scores, all_scores["baro/baro"])
    out["_pairs"] = pair_records(all_scores)
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / f"{args.split}_baseline.json").write_text(json.dumps(out, indent=1, default=str))

    md = [f"# {args.split} results (RE2-OB, n = {len(ids)})", ""] + HEADER + table_rows(main_names, out)
    if appendix_names:
        md += ["", "## Appendix (not part of the comparison)", ""] + HEADER + table_rows(appendix_names, out)
    for key in ("by_fault", "by_hop"):
        cols = sorted(set().union(*(out[n][key].keys() for n in main_names))) if main_names else []
        if not cols:
            continue
        md += ["", f"## AC@1 {key.replace('_', ' ')}", "", "| Method | " + " | ".join(cols) + " |",
               "|---|" + "---|" * len(cols)]
        for name in main_names:
            r = out[name]
            cells = [f"{r[key][c]['AC@1']['k']}/{r[key][c]['AC@1']['n']}" if c in r[key] else "—" for c in cols]
            md.append(f"| {name} | " + " | ".join(cells) + " |")
    lines = pair_lines(all_scores)
    if lines:
        md += ["", "## Paired comparisons", ""] + [f"- {ln}" for ln in lines]
    for name in main_names:
        r = out[name]
        if "vs_baro_ac1" in r:
            c = r["vs_baro_ac1"]
            md.append(f"\nMcNemar {name} vs BARO (AC@1): only {name} right = {c['a_only']}, "
                      f"only BARO right = {c['b_only']}, p = {c['p_value']:.3f}")
    (RESULTS_DIR / f"{args.split}_baseline.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
